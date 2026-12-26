@echo off
cd /d "%~dp0"
if not exist ".lensdesk-win\Scripts\python.exe" goto setup
".lensdesk-win\Scripts\python.exe" -m unittest -v
if errorlevel 1 goto failed
echo Automated checks passed. See README.md for live camera checks.
pause
exit /b 0
:setup
echo Run Start.bat first to install dependencies.
pause
exit /b 1
:failed
echo One or more checks failed. Review the output above.
pause
exit /b 1
