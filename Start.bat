@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYLAUNCHER_ALWAYS_INSTALL="
set "CHECK=import sys,tkinter,venv,platform;sys.exit(0 if sys.version_info[:2] in [(3,11),(3,12)] and sys.maxsize > 2**32 and platform.machine().upper() in ['AMD64','X86_64'] else 1)"
set "ENV=.lensdesk-win"
set "EXE=%ENV%\Scripts\python.exe"
if not exist "%EXE%" goto detect
"%EXE%" -c "%CHECK%" >nul 2>&1 && goto install
echo Existing LensDesk environment is broken. Extract the ZIP into a fresh folder.
goto fail
:detect
echo Looking for Python 3.11 or 3.12 x64 with Tk...
for %%V in (3.12 3.11) do (
    py -%%V -c "%CHECK%" >nul 2>&1 && (
        py -%%V -m venv "%ENV%" || goto fail
        goto install
    )
)
for %%V in (312 311) do (
    for %%P in ("%LocalAppData%\Programs\Python\Python%%V\python.exe" "%ProgramFiles%\Python%%V\python.exe" "C:\Python%%V\python.exe") do (
        if exist "%%~P" (
            "%%~P" -c "%CHECK%" >nul 2>&1 && (
                "%%~P" -m venv "%ENV%" || goto fail
                goto install
            )
        )
    )
)
for /f "delims=" %%P in ('where python.exe 2^>nul ^| findstr /i /v "WindowsApps"') do (
    "%%P" -c "%CHECK%" >nul 2>&1 && (
        "%%P" -m venv "%ENV%" || goto fail
        goto install
    )
)
echo No compatible Python found. Detected installations:
py -0p 2>nul
echo Install Python 3.11 x64 with Tcl/Tk, then run Start.bat again.
echo You may keep your existing Python versions.
choice /m "Open the official Python 3.11.9 Windows 64-bit installer download"
if errorlevel 2 goto fail
if errorlevel 1 start "" "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe"
exit /b 1
:install
if exist "%ENV%\ready" goto run
echo Installing camera packages. Internet is required for first setup.
"%EXE%" -m pip install -r requirements.txt || goto fail
"%EXE%" -c "import app" || goto fail
echo OK > "%ENV%\ready"
:run
"%EXE%" app.py || goto fail
exit /b 0
:fail
echo Setup or launch stopped. Check the messages above.
pause
exit /b 1
