@echo off
rem Turns on the practice bots when you sign in to Windows. Delete this file to undo.
cd /d "C:\Users\drake\OneDrive\Documents\nq-research" || exit /b
start "" ".venv\Scripts\pythonw.exe" start_at_login.py
