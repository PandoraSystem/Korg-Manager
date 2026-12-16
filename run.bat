@echo off
cd /d "%~dp0"
if not exist .venv (python -m venv .venv)
if errorlevel 1 goto :fail
call .venv\Scripts\activate
python -m pip install -r requirements.txt
if errorlevel 1 goto :fail
python main.py
if errorlevel 1 goto :fail
exit /b 0
:fail
echo.
echo FEHLER: siehe Meldung oben und korg_manager.log
echo Meldung oben bitte an Claude schicken.
pause
exit /b 1
