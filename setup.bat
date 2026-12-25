@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" goto install
for %%V in (3.11 3.12 3.13) do (
  if not exist ".venv\Scripts\python.exe" py -%%V -m venv .venv >nul 2>&1
)
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if not exist ".venv\Scripts\python.exe" goto nopython

:install
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)"
if errorlevel 1 goto wrongpython
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
if not exist ".env" copy ".env.example" ".env" >nul
".venv\Scripts\python.exe" main.py --check
if errorlevel 1 goto failed
echo.
echo Setup finished. Put your key in the .env file, then run run.bat
pause
exit /b 0

:nopython
echo Python was not found. Install Python 3.11 from https://www.python.org/downloads/
pause
exit /b 1

:wrongpython
echo This project needs Python 3.11, 3.12 or 3.13. Delete the .venv folder, install 3.11 and retry.
pause
exit /b 1

:failed
echo Setup failed. Read the messages above.
pause
exit /b 1
