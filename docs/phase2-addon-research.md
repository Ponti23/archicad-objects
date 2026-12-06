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
