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

if not exist "requirements.txt" (
    echo ERROR: requirements.txt was not found in the repository root.
    set "RESULT=1"
    goto pop_and_finish
)

set "PYTHON_CMD="
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=python"
if not defined PYTHON_CMD (
    py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=py -3"
)
if not defined PYTHON_CMD (
    python --version >nul 2>&1
    if not errorlevel 1 (
        echo ERROR: Python 3.10 or newer is required.
    ) else (
        py -3 --version >nul 2>&1
        if not errorlevel 1 (
            echo ERROR: Python 3.10 or newer is required.
        ) else (
            echo ERROR: Python 3 was not found on PATH.
            echo Install Python 3.10 or newer with Tkinter enabled and try again.
        )
    )
    set "RESULT=1"
    goto pop_and_finish
)

%PYTHON_CMD% -c "import tkinter, venv" >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is missing tkinter or venv support.
    echo Reinstall Python 3 with the standard library and Tcl/Tk enabled.
    set "RESULT=1"
    goto pop_and_finish
)

if exist "venv\Scripts\python.exe" (
    echo Existing virtual environment found; reusing venv.
    goto upgrade_pip
)

echo Creating virtual environment in venv...
%PYTHON_CMD% -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment in venv.
    set "RESULT=1"
    goto pop_and_finish
)

:upgrade_pip
echo Upgrading pip...
"venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 (
    echo ERROR: Failed to upgrade pip in the virtual environment.
    set "RESULT=1"
    goto pop_and_finish
)

echo Installing packages from requirements.txt...
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install packages from requirements.txt.
    set "RESULT=1"
    goto pop_and_finish
)

echo.
echo Virtual environment setup complete.
echo You can now run Agent Manager using windowsBatFiles\runApp.bat.

:pop_and_finish
popd

:finish
if "%PAUSE_AT_END%"=="1" pause
exit /b %RESULT%
