@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto nosetup
".venv\Scripts\python.exe" -m streamlit run app.py
pause
exit /b

:nosetup
echo Run setup.bat first.
pause
exit /b 1
