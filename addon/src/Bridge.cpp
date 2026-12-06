// *****************************************************************************
// AC20 Bridge - a localhost JSON bridge into a running Archicad 20.
//
// Design:
//   * A background thread owns a TCP listener bound to 127.0.0.1:19720.
//   * The background thread NEVER calls the Archicad API. It only queues the
//     request and posts a private window message to Archicad's main window.
//   * The main-window subclass proc runs on Archicad's UI thread, drains the
//     queue and executes the API calls. The response is handed back through a
//     std::promise, and the socket thread writes it to the client.
//   * No mouse or keyboard input is synthesised anywhere in this add-on.
// *****************************************************************************

#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <commctrl.h>

#include <atomic>
#include <chrono>
#include <cstring>
#include <cwchar>
#include <deque>
#include <fstream>
#include <future>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

#include "APIEnvir.h"
#include "ACAPinc.h"

#include "Bridge.hpp"

#pragma comment (lib, "ws2_32.lib")
#pragma comment (lib, "comctl32.lib")

#define AC20BRIDGE_VERSION   "1.0.0"
#define AC20BRIDGE_PORT      19720
#define WM_AC20BRIDGE        (WM_APP + 0x20C7)
#define AC20BRIDGE_SUBCLASS  1

struct PendingRequest {
	std::string             line;
	std::promise<std::string> promise;
};

static std::atomic<bool>        gRunning (false);
static std::atomic<bool>        gInitialized (false);
static HWND                     gMainHwnd = nullptr;
static SOCKET                   gListenSocket = INVALID_SOCKET;
static std::thread              gAcceptThread;
static std::vector<std::thread> gClientThreads;
static std::vector<SOCKET>      gClientSockets;
static std::mutex               gClientsMutex;
static std::mutex               gQueueMutex;
static std::deque<std::shared_ptr<PendingRequest> > gQueue;

// ---------------------------------------------------------------- logging

static void Log (const std::string& message)
{
	OutputDebugStringA (("AC20Bridge: " + message + "\n").c_str ());

	wchar_t tempPath[MAX_PATH] = {};
	const DWORD length = ::GetTempPathW (MAX_PATH, tempPath);
	if (length == 0 || length >= MAX_PATH)
		return;

	std::wstring filePath (tempPath);
	filePath += L"ac20bridge.log";

	std::ofstream file (filePath.c_str (), std::ios::app);
	if (file)
		file << "AC20Bridge: " << message << std::endl;
}

// ---------------------------------------------------------------- window discovery

struct FindWindowData {
	DWORD pid;
	HWND  best;
	long  bestScore;
};

static BOOL CALLBACK FindMainWindowProc (HWND hwnd, LPARAM param)
{
	FindWindowData* data = reinterpret_cast<FindWindowData*> (param);

	DWORD pid = 0;
	::GetWindowThreadProcessId (hwnd, &pid);
	if (pid != data->pid)
		return TRUE;
	if (!::IsWindowVisible (hwnd))
		return TRUE;
	if (::GetWindow (hwnd, GW_OWNER) != nullptr)
		return TRUE;

	wchar_t className[128] = {};
	::GetClassNameW (hwnd, className, 128);
	if (::_wcsicmp (className, L"#32770") == 0) // dialog box
		return TRUE;

	wchar_t title[512] = {};
	::GetWindowTextW (hwnd, title, 512);

	RECT rect = {};
	::GetWindowRect (hwnd, &rect);
	long score = (rect.right - rect.left) * (rect.bottom - rect.top);
	if (::wcsstr (title, L"ARCHICAD") != nullptr || ::_wcsicmp (className, L"Archicad") == 0 ||
		::wcsstr (title, L"ArchiCAD") != nullptr) {
		score += 1L << 30; // prefer the real Archicad frame over other process windows
	}

	if (score > data->bestScore) {
		data->bestScore = score;
		data->best = hwnd;
	}
	return TRUE;
}

static HWND FindMainWindow ()
{
	FindWindowData data;
	data.pid = ::GetCurrentProcessId ();
	data.best = nullptr;
	data.bestScore = 0;
	::EnumWindows (FindMainWindowProc, reinterpret_cast<LPARAM> (&data));
	return data.best;
}

static std::wstring GetMainWindowTitle ()
{
	if (gMainHwnd == nullptr)
		return std::wstring ();

	wchar_t title[1024] = {};
	::GetWindowTextW (gMainHwnd, title, 1024);
	return std::wstring (title);
}

// ---------------------------------------------------------------- main-thread queue

static void DrainQueue ()
{
	std::deque<std::shared_ptr<PendingRequest> > local;
	{
		std::lock_guard<std::mutex> lock (gQueueMutex);
		local.swap (gQueue);
	}
	if (local.empty ())
		return;

	const std::wstring title = GetMainWindowTitle ();
	for (std::deque<std::shared_ptr<PendingRequest> >::iterator it = local.begin ();
		 it != local.end (); ++it) {
		std::string response;
		try {
			response = HandleRequest ((*it)->line, title);
		} catch (...) {
			response = "{\"ok\":false,\"error\":\"unhandled bridge exception\"}";
		}
		(*it)->promise.set_value (response);
	}
}

static LRESULT CALLBACK MainWindowProc (HWND hwnd, UINT message, WPARAM wParam,
										LPARAM lParam, UINT_PTR subclassId, DWORD_PTR)
{
	if (message == WM_AC20BRIDGE) {
		DrainQueue ();
		return 0;
	}
	return ::DefSubclassProc (hwnd, message, wParam, lParam);
}

// ---------------------------------------------------------------- socket server

static bool StartServer ()
{
	WSADATA wsaData = {};
	if (::WSAStartup (MAKEWORD (2, 2), &wsaData) != 0) {
		Log ("WSAStartup failed");
		return false;
	}

	gListenSocket = ::socket (AF_INET, SOCK_STREAM, IPPROTO_TCP);
	if (gListenSocket == INVALID_SOCKET) {
		Log ("socket() failed");
		::WSACleanup ();
		return false;
	}

	const BOOL reuse = TRUE;
	::setsockopt (gListenSocket, SOL_SOCKET, SO_REUSEADDR,
				  reinterpret_cast<const char*> (&reuse), sizeof (reuse));

	sockaddr_in address = {};
	address.sin_family = AF_INET;
	address.sin_port = htons (AC20BRIDGE_PORT);
	address.sin_addr.s_addr = htonl (INADDR_LOOPBACK); // localhost only

	if (::bind (gListenSocket, reinterpret_cast<sockaddr*> (&address), sizeof (address)) != 0) {
		Log ("bind to 127.0.0.1:" + std::to_string (AC20BRIDGE_PORT) + " failed (port in use?)");
		::closesocket (gListenSocket);
		gListenSocket = INVALID_SOCKET;
		::WSACleanup ();
		return false;
	}

	if (::listen (gListenSocket, SOMAXCONN) != 0) {
		Log ("listen() failed");
		::closesocket (gListenSocket);
		gListenSocket = INVALID_SOCKET;
		::WSACleanup ();
		return false;
	}

	gRunning = true;
	const SOCKET listenSocket = gListenSocket;
	gAcceptThread = std::thread ([listenSocket] () {
		while (gRunning) {
			sockaddr_in peer = {};
			int peerLength = sizeof (peer);
			SOCKET client = ::accept (listenSocket, reinterpret_cast<sockaddr*> (&peer), &peerLength);
			if (client == INVALID_SOCKET) {
				if (!gRunning)
					break;
				::Sleep (50);
				continue;
			}

			{
				std::lock_guard<std::mutex> lock (gClientsMutex);
				gClientSockets.push_back (client);
				gClientThreads.push_back (std::thread ([client] () {
					std::string buffer;
					char chunk[4096];

					while (gRunning) {
						const int received = ::recv (client, chunk, sizeof (chunk), 0);
						if (received <= 0)
							break;

						buffer.append (chunk, static_cast<std::size_t> (received));

						std::string::size_type newline;
						while ((newline = buffer.find ('\n')) != std::string::npos) {
							std::string line = buffer.substr (0, newline);
							buffer.erase (0, newline + 1);
							if (!line.empty () && line[line.size () - 1] == '\r')
								line.erase (line.size () - 1);
							if (line.empty ())
								continue;

							std::shared_ptr<PendingRequest> request = std::make_shared<PendingRequest> ();
							request->line = line;
							std::future<std::string> future = request->promise.get_future ();

							{
								std::lock_guard<std::mutex> queueLock (gQueueMutex);
								gQueue.push_back (request);
							}

							if (gMainHwnd == nullptr || !::PostMessageW (gMainHwnd, WM_AC20BRIDGE, 0, 0)) {
								request->promise.set_value (
									"{\"ok\":false,\"error\":\"Archicad main window is not available\"}");
							}

							std::string response;
							while (gRunning) {
								if (future.wait_for (std::chrono::milliseconds (100)) == std::future_status::ready) {
									response = future.get ();
									break;
								}
							}
							if (!gRunning)
								break;

							if (response.empty ())
								response = "{\"ok\":false,\"error\":\"bridge is stopping\"}";
							response.push_back ('\n');

							const char* data = response.c_str ();
							std::size_t remaining = response.size ();
							while (remaining > 0) {
								const int sent = ::send (client, data, static_cast<int> (remaining), 0);
								if (sent <= 0) {
									remaining = 0;
									break;
								}
								data += sent;
								remaining -= static_cast<std::size_t> (sent);
							}
						}
					}

					::shutdown (client, SD_BOTH);
					::closesocket (client);
				}));
			}
		}
	});

	Log ("listening on 127.0.0.1:" + std::to_string (AC20BRIDGE_PORT));
	return true;
}

static void StopServer ()
{
	if (!gRunning)
		return;

	gRunning = false;

	if (gListenSocket != INVALID_SOCKET) {
		::closesocket (gListenSocket);
		gListenSocket = INVALID_SOCKET;
	}

	if (gAcceptThread.joinable ())
		gAcceptThread.join ();

	std::vector<std::thread> clientThreads;
	{
		std::lock_guard<std::mutex> lock (gClientsMutex);
		for (std::size_t i = 0; i < gClientSockets.size (); ++i) {
			::shutdown (gClientSockets[i], SD_BOTH);
			::closesocket (gClientSockets[i]);
		}
		gClientSockets.clear ();
		clientThreads.swap (gClientThreads);
	}

	for (std::size_t i = 0; i < clientThreads.size (); ++i) {
		if (clientThreads[i].joinable ())
			clientThreads[i].join ();
	}

	{
		std::lock_guard<std::mutex> lock (gQueueMutex);
		gQueue.clear ();
	}

	::WSACleanup ();
	Log ("stopped");
}

// ---------------------------------------------------------------- add-on entry points

API_AddonType __ACDLL_CALL CheckEnvironment (API_EnvirParams* envir)
{
	if (envir != nullptr) {
		envir->addOnInfo.name = "AC20 Bridge";
		envir->addOnInfo.description = "Localhost JSON bridge for ac20ctl; no simulated mouse or keyboard input";
	}
	return APIAddon_Preload;
}

GSErrCode __ACDLL_CALL RegisterInterface (void)
{
	return NoError;
}

GSErrCode __ACDLL_CALL Initialize (void)
{
	if (gInitialized)
		return NoError;
	gInitialized = true;

	gMainHwnd = FindMainWindow ();
	if (gMainHwnd != nullptr) {
		char buffer[64] = {};
		::wsprintfA (buffer, "0x%p", gMainHwnd);
		Log (std::string ("main window ") + buffer);
		if (!::SetWindowSubclass (gMainHwnd, MainWindowProc, AC20BRIDGE_SUBCLASS, 0))
			Log ("SetWindowSubclass failed");
	} else {
		Log ("Archicad main window not found; requests will report an error");
	}

	Log (std::string ("add-on ") + AC20BRIDGE_VERSION + " initialising");
	if (!StartServer ())
		Log ("server did not start");
	return NoError;
}

GSErrCode __ACDLL_CALL FreeData (void)
{
	StopServer ();

	if (gMainHwnd != nullptr) {
		::RemoveWindowSubclass (gMainHwnd, MainWindowProc, AC20BRIDGE_SUBCLASS);
		gMainHwnd = nullptr;
	}

	gInitialized = false;
	return NoError;
}
