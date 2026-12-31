@echo off
rem Double-click once: lets Windows find Claude Code when you type claude in a terminal. Changes only your own user PATH.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0add_claude_to_path.ps1"
pause
