@echo off
setlocal

set "PAUSE_AT_END=1"
if /I "%~1"=="/nopause" set "PAUSE_AT_END=0"
set "RESULT=0"

for %%I in ("%~dp0..") do set "REPO_ROOT=%%~fI"
pushd "%REPO_ROOT%" >nul 2>&1
if errorlevel 1 (
    echo ERROR: Could not switch to repository root: "%REPO_ROOT%"
    set "RESULT=1"
    goto finish
)

if not exist "venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found in venv.
    echo Run windowsBatFiles\makeEnvFromRequirements.bat first to create it.
    set "RESULT=1"
    goto pop_and_finish
)

if not exist "src\projectMain.py" (
    echo ERROR: Application entry point not found: src\projectMain.py
    set "RESULT=1"
    goto pop_and_finish
)

if exist "venv\Scripts\activate.bat" call "venv\Scripts\activate.bat"

echo Agent Manager is starting: it takes a while to start up...
"venv\Scripts\python.exe" -m src.projectMain
set "RESULT=%ERRORLEVEL%"

if exist "venv\Scripts\deactivate.bat" call "venv\Scripts\deactivate.bat"

if not "%RESULT%"=="0" (
    echo Agent Manager exited with error code %RESULT%.
) else (
    echo Agent Manager has finished.
)

:pop_and_finish
popd

:finish
if "%PAUSE_AT_END%"=="1" pause
exit /b %RESULT%
