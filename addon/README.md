# AC20 Bridge — a native Archicad 20 add-on for `ac20ctl`

This folder contains the C++ source of a native Archicad 20 add-on that replaces
the SendInput GUI automation in `tools/ac20ctl.py` for model commands. The
owner can keep using the mouse and keyboard while an agent drives Archicad: the
add-on makes API calls directly, with no simulated clicks or key presses.

The old Win32 backend is still available as `ac20ctl <command> --gui`, and
`ac20ctl screenshot` still uses `PrintWindow` (capturing pixels does not move the
cursor or steal focus).

## What it does

- Listens on **127.0.0.1:19720** (TCP, loopback only) with one JSON object per
  line.
- Runs **every Archicad API call on Archicad's main/UI thread**. A background
  socket thread only queues requests and posts a private `WM_APP` message to the
  Archicad main window. A window subclass proc drains the queue on the main
  thread and replies through a `std::promise`.
- Wraps model changes in `ACAPI_CallUndoableCommand`, so they appear in Undo
  like a normal editing action.
- POC commands: `status`, `wall`, `list`, `place-window`, `set-param`.

Why the window-subclass hook instead of a modeless palette: it needs no `.grc`
resource, no visible palette and no menu item. `ACAPI_GetMainWindow` is avoided
too; the main frame is found with `EnumWindows` by process ID. This keeps the
add-on small and avoids any GUI of its own.

## Prerequisites (not in this repo)

### 1. ARCHICAD 20 API Development Kit (login required)

The DevKit contains `Support\Inc\ACAPinc.h`, `Support\Lib\Win\ACAP_STAT.lib` and
the GSRoot/GSUtils import libraries.

- Official page: <https://archicadapi.graphisoft.com/downloads/>
- Graphisoft ID sign-in is required. The page says "Authentication required"
  until you sign in.
- The public GitHub repository only publishes DevKits from Archicad 22 onward
  (<https://github.com/GRAPHISOFT/archicad-api-devkit/releases>); it does **not**
  contain Archicad 20.
- The old public FTP path (`graphisoft.com/ftp/develop/apidevkit/`) is gone
  (404) and the Wayback Machine only archived up to AC14.
- A local search found no `ACAPinc.h`, `ACAP_STAT.lib` or "API Development Kit"
  folder on C:, D:, E: or F: before this work.

Extract the DevKit and point `AC20_DEVKIT` at the folder that contains
`Support\Inc\ACAPinc.h`.

### 2. A compiler / build tools

Archicad 20 add-ons must be x64 DLLs and must link the DevKit's `ACAP_STAT.lib`.
The task target is the **v140 (VS2015) C++ toolset**; VS2022 Build Tools can
install it as an individual component.

- Disk: about **4–6 GB** for Build Tools + v140 + a Windows 10 SDK (the machine
  currently has ~114 GB free on C:).
- Admin/UAC: the Visual Studio installer needs elevation. An agent cannot
  answer the UAC prompt; this is an owner step.

Exact command (verified component IDs from the VS2022 build-tools component
page):

```powershell
winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --accept-package-agreements --accept-source-agreements --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools --add Microsoft.VisualStudio.Component.VC.140 --add Microsoft.VisualStudio.Component.VC.Tools.x86.x64 --add Microsoft.VisualStudio.Component.Windows10SDK.19041 --includeRecommended"
```

If `winget` is unavailable, use the Visual Studio Installer GUI:
**Desktop development with C++** → **Individual components** →
**MSVC v140 - VS 2015 C++ build tools (v14.00)** and a Windows 10 SDK.

Toolset note: the stock Archicad 20 `.apx` files in this installation import
`MSVCP100.dll` / `MSVCR100.dll`, i.e. they were built with VS2010 (v100). The
v140 toolset is the requested compromise. If the add-on fails to load because
the VCRUNTIME140 runtime is missing, install the VC++ 2015–2022 x64
redistributable or copy the runtime DLLs next to `ARCHICAD.exe`. Building with
the v100 toolset (VS2010) would match the stock add-ons exactly, if you have it.

## Build

```powershell
powershell -ExecutionPolicy Bypass -File addon\build.ps1 -DevKit C:\AC20DevKit
```

The script finds MSBuild with `vswhere`, builds
`addon\AC20Bridge.vcxproj` (x64, Release, v140) and writes:

```
addon\build\x64\Release\AC20Bridge.apx
```

Use `-Toolset v143` if you deliberately want a newer MSVC. Use `-Configuration
Debug` for a debug build (links `ACAP_STATD.lib`).

## Install (owner step) and restart

```powershell
powershell -ExecutionPolicy Bypass -File addon\build.ps1 -DevKit C:\AC20DevKit -Install
```

That copies the `.apx` to:

```
E:\Archicad\ArchiCAD 20 PORTABLE\ARCHICAD 20\Add-Ons\AC20Bridge.apx
```

If Archicad is running and has the previous `.apx` loaded, Windows may lock the
file. Close Archicad before replacing it, or copy it manually after closing.

**Archicad only loads a new add-on at startup. This repository never restarts
Archicad automatically.** Restart it yourself when it is safe, then:

```powershell
tools\ac20ctl.cmd status
```

Expected: `addon : alive  AC20 Bridge 1.0.0`, the Archicad version/build, and the
open project name.

If it is not listed, open **Options → Add-On Manager** and enable
**AC20Bridge** (some installations require an explicit enable), then restart.

## Protocol

One UTF-8 JSON object per line, request and response. The response echoes the
request `id`.

| Request | Fields | Result |
| --- | --- | --- |
| `status` | — | `alive`, `addon`, `addonVersion`, `archicadVersion`, `build`, `title`, `project`, `endpoint`, `mainThread` |
| `wall` | `x1 y1 x2 y2` (mm), optional `height`, `thickness` (mm) | `guid`, endpoints, `length`, `height`, `thickness` (mm) |
| `list` | optional `type` (`wall`, `window`, `door`, `object`, `slab`, `roof`, `column`, `beam`, `zone`, `mesh`, `all`) | `type`, `count`, `items[]` with `guid`, `type`, `floor`, `layer`, and type-specific geometry (mm) |
| `place-window` | `wall` (guid), `offset` (mm), optional `name` (default `AU Multi Window`) | `guid`, `wall`, `offset`, `libraryPart`, `width`, `height` |
| `set-param` | `guid`, `name`, `value` (number or string) | `guid`, `name`, `value`, `paramType`, `element` |

Errors: `{"id":1,"ok":false,"error":"...","code":<GSErrCode>}`.

Example:

```json
{"id":1,"cmd":"status"}
{"id":2,"cmd":"wall","x1":0,"y1":0,"x2":4000,"y2":0}
{"id":3,"cmd":"list","type":"window"}
{"id":4,"cmd":"place-window","wall":"<wall-guid>","offset":2000,"name":"AU Multi Window"}
{"id":5,"cmd":"set-param","guid":"<window-guid>","name":"b","value":1200}
```

## CLI mapping

```powershell
tools\ac20ctl.cmd status
tools\ac20ctl.cmd wall 0 0 4000 0
tools\ac20ctl.cmd list window
tools\ac20ctl.cmd place-window <wallGuid> 2000 --name "AU Multi Window"
tools\ac20ctl.cmd set-param <windowGuid> b 1200
tools\ac20ctl.cmd screenshot showcase\live\native.png
```

The legacy backend is explicit:

```powershell
tools\ac20ctl.cmd status --gui
tools\ac20ctl.cmd wall 0 0 4000 0 --gui
tools\ac20ctl.cmd place-window 640 420 --gui
```

## Limitations (POC)

- Simple GDL parameters only; array parameters return a clear error.
- The library part is found by its loaded name and must be a Window part.
- Fixed port 19720; one Archicad instance.
- No authentication beyond binding to loopback. Any local process can drive the
  open project while the add-on is loaded. Remove the `.apx` when not needed.
- Requests execute when Archicad's message loop is running. A modal dialog
  blocks them until it closes.
- Screenshots are not an add-on strength; `ac20ctl screenshot` keeps the
  `PrintWindow` capture.

## Troubleshooting

- Add-on did not load: check `%TEMP%\ac20bridge.log`. It records startup, the
  main-window handle, bind failures and shutdown.
- `tools\ac20ctl.cmd status` says the bridge is unreachable: check the log for
  a bind error, confirm `AC20Bridge.apx` is in `Add-Ons`, and restart Archicad.
- Build cannot find `ACAPinc.h` / `ACAP_STAT.lib`: pass `-DevKit` or set
  `AC20_DEVKIT`.
- Build cannot find MSBuild/v140: install the Build Tools components above
  (admin/UAC).
- Add-on loads but `place-window` cannot find the part: link the
  `build-ac20` library folder in the project (**Library Manager → Add Linked
  Library**) so **AU Multi Window** is loaded.
