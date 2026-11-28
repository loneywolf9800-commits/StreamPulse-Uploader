@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
where python >nul 2>nul
if errorlevel 1 (
 where py >nul 2>nul
 if errorlevel 1 goto missing
 set "PY=py -3"
) else (
 set "PY=python"
)
if not exist ".venv\Scripts\python.exe" (
 %PY% -m venv .venv || goto fail
)
".venv\Scripts\python.exe" launcher.py
if errorlevel 1 goto fail
exit /b 0
:missing
echo Install Python 3.11 or 3.12: https://www.python.org/downloads/windows/
echo Enable Add Python to PATH during installation.
pause
exit /b 1
:fail
echo Startup failed. See error above.
pause
exit /b 1
