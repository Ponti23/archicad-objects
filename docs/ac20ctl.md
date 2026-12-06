# ac20ctl — drive the running Archicad 20

`tools/ac20ctl.py` has two backends:

1. **Native add-on (default for model commands).** A localhost JSON line
   socket at `127.0.0.1:19720`, served by the `AC20 Bridge` C++ add-on in
   [`addon/`](../addon/README.md). The add-on makes Archicad API calls on
   Archicad's main thread, so nothing moves the mouse, injects keys or steals
   focus. The owner can use the computer normally while an agent drives
   Archicad.
2. **Legacy Win32 backend (`--gui`).** The original `ac20ctl` behaviour:
   `PrintWindow` capture, `SendInput` keys/clicks, foreground tricks and
   Toolbox template matching. It is kept as an explicit fallback. The old
   commands that have no native equivalent (`focus`, `keys`, `move`, `click`,
   `tool`, `view`) remain GUI-only. `screenshot` always uses `PrintWindow`
   because pixel capture is safe and works without focus.

The add-on must be built once (it needs the graphisoft login-gated AC20 API
DevKit and a C++ toolset) and Archicad must be restarted to load it. Until then
the default model commands report a clean "cannot reach the AC20 Bridge" error
and `--gui` still works. Build/install instructions are in
[`addon/README.md`](../addon/README.md).

It needs a working Python 3 with Pillow and numpy for the GUI fallback. On this
PC `python` on PATH is broken, but the `py` launcher works.

## Run it

```powershell
tools\ac20ctl.cmd status
# or
py tools\ac20ctl.py status
```

Use `--json` on the add-on commands to print the raw result object (useful for
agents and tests). Use `--host`, `--port` and `--timeout` to point at a
different bridge (both before and after the subcommand work).

## Command audit and backend table

| Command | Default backend | `--gui` fallback | Notes |
| --- | --- | --- | --- |
| `status` | add-on | `status --gui` | Add-on: version, build, project, endpoint, main-thread flag. GUI: window, rect, focus, minimized. |
| `wall x1 y1 x2 y2` | add-on | `wall ... --gui` | Add-on: `ACAPI_Element_Create` inside an undoable command, mm coordinates. GUI: Toolbox + Tracker typing. Add `--height`/`--thickness` (mm) on the add-on. |
| `list [type]` | add-on | — | New. `ACAPI_Element_GetElemList` + `ACAPI_Element_Get`; guid, type, floor, layer and basic geometry in mm. |
| `place-window <wallGuid> <offset_mm> [--name "..."]` | add-on | `place-window x y --gui` | Add-on: finds the library part by name, sets `owner`/`objLoc`/`libInd`, creates it. GUI: clicks the wall with the active Window tool. |
| `set-param <guid> <name> <value>` | add-on | — | New. `ACAPI_Element_GetMemo(APIMemoMask_AddPars)` + `ACAPI_Element_Change` inside an undoable command. Simple parameters only. |
| `screenshot <out.png>` | GUI | n/a | Kept. `PrintWindow` capture; safe, no focus change. `--screen` grabs the visible screen area. |
| `focus` | GUI | n/a | GUI-only; foreground lock workaround. |
| `keys "<spec>"` | GUI | n/a | GUI-only; simulated keys. |
| `move x y` | GUI | n/a | GUI-only; simulated pointer move. |
| `click x y` | GUI | n/a | GUI-only; simulated click. |
| `tool wall\|door\|window\|arrow` | GUI | n/a | GUI-only; Toolbox template matching. |
| `view plan\|3d\|axo\|perspective\|elevation` | GUI | n/a | GUI-only; sends function keys / clicks tabs. |

Old examples, now explicit:

```powershell
tools\ac20ctl.cmd status --gui
tools\ac20ctl.cmd screenshot showcase\live\shot.png
tools\ac20ctl.cmd wall 0 0 4000 0 --gui
tools\ac20ctl.cmd view axo
```

New native examples:

```powershell
tools\ac20ctl.cmd status
tools\ac20ctl.cmd wall 0 0 4000 0
tools\ac20ctl.cmd list window
tools\ac20ctl.cmd place-window <wallGuid> 2000 --name "AU Multi Window"
tools\ac20ctl.cmd set-param <windowGuid> b 1200
```

## How the native backend works

- The CLI sends one UTF-8 JSON object per line and reads one JSON reply. The
  full protocol is in [`addon/README.md`](../addon/README.md).
- The add-on binds only to `INADDR_LOOPBACK` (127.0.0.1:19720).
- The socket thread never calls the Archicad API. It queues the request and
  posts a private `WM_APP` message to the Archicad main window. A window
  subclass proc drains the queue on the UI thread, calls the API, and hands the
  response back through a `std::promise`.
- Model changes are wrapped in `ACAPI_CallUndoableCommand`.
- There is no simulated mouse or keyboard input in the add-on.

## How the legacy GUI backend works (and why some parts are careful)

- **Coordinates are physical pixels.** The process sets
  `DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2` so `ClientToScreen`, `SetCursorPos`
  and the captured image all agree. On a mixed-DPI multi-monitor setup an
  unaware process scales some calls and not others, which makes clicks land in
  the wrong place.
- **Focus without the foreground lock.** `focus` uses the
  `AttachThreadInput` + Alt-key + `SetForegroundWindow` trick.
- **Toolbox tools are found by template matching**, not fixed pixels, because
  the Toolbox scrolls and its top moves between views (the Info Box is hidden
  in some views). After `Esc` returns to the Arrow tool, the command grabs the
  screen and matches `tools/icons/*.png` against the left Toolbox column.
  PrintWindow on this DPI-aware window returns a bitmap whose vertical layout
  does **not** line up with the real cursor, so matching and clicking both use
  screen grabs.
- **Typed coordinates.** In the Tracker a bare digit is ignored; a letter
  chooses the field. So a point is entered as `x<X>Enter`, `y<Y>Enter`, then
  Enter to place it, and a wall endpoint as `r<length>Enter`, `a<angle>Enter`,
  Enter. `wall` computes length and angle from the two coordinates.

## Known flaky parts of the GUI fallback

- Toolbox template matching assumes the default Archicad 20 tool icons at the
  current DPI. A different theme, tool set, or display scale may need
  re-capturing `tools/icons/*.png`.
- The fallback screen grab used by `--screen` and by tool detection needs the
  Archicad window visible. If it is minimised, `focus` first.
- `place-window --gui` places whatever Window library part is currently active
  in the Toolbox; set it to **AU Multi Window** in *Window Default Settings*
  first (Window tool double-click or the Info Box part popup), then call
  `place-window`.
- `view elevation` clicks the South Elevation tab at a default position; pass
  `--tab-x/--tab-y` if the tab bar differs.
- The Tracker is sensitive to the surrounding state (a stray guide line or a
  half-finished operation can swallow input). `tool` and `wall` send `Esc`
  first, which cancels pending input.

## Native add-on limitations

- Simple GDL parameters only; array parameters return a clear error.
- Fixed port 19720; one Archicad instance.
- No authentication beyond loopback binding. Any local process can drive the
  open project while the add-on is loaded. Remove the `.apx` when not needed.
- Requests execute when Archicad's message loop is running; a modal dialog
  blocks them until it closes.
- The add-on is loaded at startup only; a restart is an owner step.
