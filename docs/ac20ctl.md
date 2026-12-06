# ac20ctl — drive the running Archicad 20

Archicad 20 has no JSON API and no Python palette (those arrived in Archicad
24). `tools/ac20ctl.py` therefore talks to the Archicad 20 window that is
already open through the Win32 API: it finds the main window, captures it
without needing focus, raises it, injects keys and clicks, and drives AC20's
own tools and coordinate Tracker.

It needs a working Python 3 with Pillow and numpy. On this PC `python` on PATH
is broken, but the `py` launcher works and Pillow/numpy are installed.

## Run it

```powershell
tools\ac20ctl.cmd status
# or
py tools\ac20ctl.py status
```

## Commands

| Command | What it does |
| --- | --- |
| `status` | Is Archicad running, window title, open project, rect, focus |
| `screenshot <out.png>` | PrintWindow capture; works even when Archicad is not focused |
| `screenshot <out.png> --screen` | Screen grab; includes menus, dialogs and popups |
| `focus` | Raise Archicad despite the Windows foreground lock |
| `keys "<spec>"` | Send keys. Literal text plus `\t` Tab, `\r` Enter, `\e` Esc, `{f2}`, `{ctrl+shift+o}` chords |
| `move x y` | Move the pointer to client coordinates |
| `click x y [--button right] [--count n]` | Click client coordinates |
| `tool wall\|door\|window\|arrow` | Activate a Toolbox tool |
| `wall x1 y1 x2 y2` | Draw a straight wall from model coordinates |
| `place-window x y` | Place the active Window part on the wall under client (x,y) |
| `view plan\|3d\|axo\|perspective\|elevation` | Switch view (F2 / F3 / Ctrl+F3 / Shift+F3 / South Elevation tab) |

Examples:

```powershell
tools\ac20ctl.cmd screenshot showcase\live\shot.png
tools\ac20ctl.cmd wall 0 0 4000 0
tools\ac20ctl.cmd view axo
```

## How it works (and why some parts are careful)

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

## Known flaky parts

- Toolbox template matching assumes the default Archicad 20 tool icons at the
  current DPI. A different theme, tool set, or display scale may need
  re-capturing `tools/icons/*.png`.
- The fallback screen grab used by `--screen` and by tool detection needs the
  Archicad window visible. If it is minimised, `focus` first.
- `place-window` places whatever Window library part is currently active in
  the Toolbox; set it to **AU Multi Window** in *Window Default Settings*
  first (Window tool double-click or the Info Box part popup), then call
  `place-window`.
- `view elevation` clicks the South Elevation tab at a default position; pass
  `--tab-x/--tab-y` if the tab bar differs.
- The Tracker is sensitive to the surrounding state (a stray guide line or a
  half-finished operation can swallow input). `tool` and `wall` send `Esc`
  first, which cancels pending input.
