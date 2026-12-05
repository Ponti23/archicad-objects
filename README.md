# Archicad objects

## Archicad 20

```powershell
python ac20.py build
python ac20.py extract "build-ac20/AU Multi Window.gsm" extracted
python ac20.py check "build-ac20/AU Multi Window.gsm"
python ac20.py raw help
```

`build` uses the Archicad 30 converter to compile the HSF folders under `src/`
and export Archicad 20-compatible XML. The Archicad 20 converter writes the
final GSMs to `build-ac20/`. Converter paths are defined in `ac20.py`.

`extract` exports readable XML with embedded GDL scripts. `check` verifies that
the Archicad 20 converter can read, rebuild, and reread the GSM. Place the
windows in an Archicad 20 project to verify their behavior and geometry.
