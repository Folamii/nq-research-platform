@echo off
rem Double-click once: makes the practice bots start whenever you sign in to Windows.
copy /y "%~dp0Start trading bots.cmd" "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\" >nul
if errorlevel 1 (echo It did not work. Tell Claude.) else (echo Done. Your bots will now start by themselves when you sign in to Windows.)
pause
