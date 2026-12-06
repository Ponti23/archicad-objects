# Phase 2 research — a real Archicad 20 C++ add-on

Research only; nothing was installed. Goal: decide whether a native
Archicad 20 add-on listening on a local pipe/socket is a better automation
route than `ac20ctl` (UI automation).

## What Archicad 20 offers

- AC20 has **no JSON API and no Python palette**; those arrived in AC24+. The
  only supported native automation is a **C++ Add-On** built with the
  Graphisoft **Archicad API (ACAPI)**.
- An add-on is a native DLL loaded into the Archicad process. It can register
  menu commands and palettes, subscribe to notifications, and create/modify
  model elements (walls, windows/doors, slabs, library parts).

## Is a local pipe/socket feasible?

Yes, and it is the clean design.

- Start a worker thread in the add-on that listens on `127.0.0.1:<port>` (TCP)
  or a named pipe.
- ACAPI calls must run on Archicad's **main/UI thread**; calling from a
  secondary thread is unsupported. So the listener thread should only queue
  requests, and a main-thread handler (a timer / `ACAPI_OnCommand` / idle
  callback) executes the API calls and replies.
- Commands map naturally to ACAPI:
  - `draw_wall` -> build an `API_WallType` and `ACAPI_Element_Create`.
  - `place_window` -> `ACAPI_Element_Create` on the host wall with the window
    library part (`ACAPI_LibPart_Get` + window element), setting opening width
    and position from our `AU Multi Window` GSM.
  - `query` -> `ACAPI_Element_Get` / navigator queries.
- Screenshots are not an add-on strength; keep using the existing PrintWindow
  capture from `ac20ctl`.

Benefits over UI automation: exact geometry, no coordinate/toolbox
fragility, no foreground/focus issues, scriptable without a human-looking
mouse. Cost: a build toolchain and the SDK.

## What must be installed

1. **ARCHICAD 20 API Development Kit** — download from the Graphisoft
   developer site (registration/login required). It ships headers, libs,
   examples and the add-on registration format.
2. **Visual Studio 2015 with the v140 C++ toolset (x64)** — AC20 binaries were
   built with VS2015, so the add-on must use the matching toolset for ABI
   compatibility. VS2019/VS2022 with the "v140 build tools" component also
   works. This is a multi-GB install, i.e. the "big" item.
3. Copy the built DLL into AC20's `Add-Ons` folder (or register it) and restart
   Archicad.

This PC currently has **no Visual Studio** and a **broken `python` on PATH**
(`py` works), so Phase 2 cannot be built here without a large install and a
Graphisoft download/login.

## Verdict

- **Feasible**: yes. A socket-driven C++ add-on is the correct long-term
  automation layer for AC20 and far more reliable than UI automation.
- **Not done now**: it needs the multi-GB VS2015 (v140) toolchain plus the
  AC20 API DevKit (login-gated). That is the "install something big" budget we
  were told to avoid.
- **Recommended next step** (when the owner approves a big install): install
  VS2015/v140 build tools, obtain the AC20 API DevKit, and build a small
  add-on that serves `127.0.0.1:20100` with `draw_wall`, `place_window` and
  `query`. Then `ac20ctl` becomes a thin client, and the current Win32 layer is
  kept only for screenshots.

# Phase 2 status (implementation pass)

The research above is kept for context. This section records what was actually
checked and built in the later implementation pass.

## DevKit location and availability

- A recursive search of C:, D:, E: and F: found **no** `ACAPinc.h`,
  `ACAP_STAT.lib`, `APIDevKit` or "API Development Kit" folder.
- The AC20 portable install has no DevKit: `E:\Archicad\ArchiCAD 20 PORTABLE\
  ARCHICAD 20` and its `Add-Ons` folder contain only runtime add-ons. The
  installer payload is the application, not the DevKit.
- The official download is
  <https://archicadapi.graphisoft.com/downloads/> and requires a **Graphisoft
  ID login** ("Authentication required" is returned to an anonymous request).
- The public GitHub repository
  <https://github.com/GRAPHISOFT/archicad-api-devkit/releases> starts at
  release `22.5002`; there is no AC20 tag or asset. Its history/branches do not
  contain an AC20 DevKit.
- The old public FTP folder
  `http://www.graphisoft.com/ftp/develop/apidevkit/` now returns 404. The
  Wayback Machine only archived files up to AC14 (`APIDevKit 14.2550.exe`,
  etc.), not AC20.
- Conclusion: the AC20 DevKit is **not obtainable without an owner login**. It
  is deliberately not committed to the repository; `addon/build.ps1` looks for
  it through `AC20_DEVKIT` and common folders.

## Toolset findings

- No Visual Studio, MSBuild or `cl.exe` was installed. `winget` is not usable
  on this profile (its shim points at a missing user profile), and installing
  Visual Studio needs an administrator/UAC prompt. The machine has ~114 GB free
  on C:, and Build Tools + v140 + Windows SDK is roughly 4–6 GB.
- Verified VS2022 Build Tools component IDs:
  `Microsoft.VisualStudio.Component.VC.140`,
  `Microsoft.VisualStudio.Component.VC.Tools.x86.x64`,
  `Microsoft.VisualStudio.Component.Windows10SDK.19041` (also 18362/20348 and
  Windows 11 SDKs exist). The exact command is in `addon/README.md`.
- Inspecting the stock AC20 `.apx` files showed that all 51 of them import
  `MSVCP100.dll` / `MSVCR100.dll` — they were built with **VS2010 (v100)**, not
  v140. The requested v140 toolset is a reasonable newer choice, but the add-on
  then needs the VCRUNTIME140 runtime. If exact ABI/CRT matching matters, build
  with v100 instead. The project file exposes the toolset so either can be
  used.

## Chosen main-thread design

AC20 has no idle/timer callback in the public API that is safe to use from a
worker thread. The implementation in `addon/src` uses:

1. `EnumWindows` (by process ID, preferring the largest ARCHICAD-titled frame)
   to find the main window in `Initialize`, without relying on
   `ACAPI_GetMainWindow`.
2. `SetWindowSubclass` on that window and a private `WM_APP` message.
3. The socket thread queues a request and `PostMessage`s the window. The
   subclass proc runs on Archicad's UI thread, drains the queue, executes the
   API calls and fulfils a `std::promise`; the socket thread writes the reply.

This needs no `.grc` resource, no modeless palette and no menu item, and it
keeps every API call on the main thread. Modifications are inside
`ACAPI_CallUndoableCommand`.

The POC commands are implemented against the AC20-era API names
(`ACAPI_Element_GetDefaults`, `ACAPI_Element_Create`, `ACAPI_Element_Get`,
`ACAPI_Element_GetHeader`, `ACAPI_Element_GetElemList`,
`ACAPI_Element_GetMemo`, `ACAPI_Element_Change`,
`ACAPI_LibPart_Search`, `ACAPI_Goodies(APIAny_*Parameters*)`). The AC22 public
DevKit was used as a source-level reference for the call patterns, because AC20
and AC22 share them; the shipped source still compiles against the AC20
headers.

## What was verified

- `tools/ac20ctl.py` now defaults model commands to the socket and keeps the
  Win32 backend behind `--gui`. `screenshot` still uses `PrintWindow`.
- A fake-bridge test suite (`tests/test_ac20ctl_protocol.py`) starts a
  localhost JSON server and drives the real CLI for `status`, `wall`, `list`,
  `place-window`, `set-param`, global options and the unreachable-bridge error.
  All 7 tests pass without Archicad.
- The live GUI backend was exercised: `status --gui` found the running
  Archicad 20, and `screenshot` captured without moving the pointer or stealing
  focus. Archicad was minimised at the time, so that preflight capture is blank
  and is not used as proof.
- The add-on itself was **not compiled or loaded**: the DevKit is login-gated
  and no compiler is installed. Live add-on commands therefore report a clean
  "cannot reach the AC20 Bridge" error until the owner performs the steps
  below.

## Remaining owner steps

1. Sign in at <https://archicadapi.graphisoft.com/downloads/> with a Graphisoft
   ID and download the **ARCHICAD 20 API Development Kit**.
2. Extract it, for example to `C:\AC20DevKit`.
3. Install VS2022 Build Tools with the v140 component and a Windows 10 SDK
   (admin/UAC, ~4–6 GB), or use the Visual Studio Installer GUI.
4. Run `powershell -ExecutionPolicy Bypass -File addon\build.ps1 -DevKit
   C:\AC20DevKit -Install`.
5. Restart Archicad 20 yourself (the add-on loads only at startup); use
   **Options → Add-On Manager** if it needs enabling.
6. Link the `build-ac20` library folder if **AU Multi Window** is not loaded.
7. Re-run `tools\ac20ctl.cmd status` and the live commands.
