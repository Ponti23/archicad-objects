@echo off
rem ac20ctl - drive the Archicad 20 instance that is already running.
rem Thin wrapper so you can call "ac20ctl ..." without remembering the interpreter.
py "%~dp0ac20ctl.py" %*
