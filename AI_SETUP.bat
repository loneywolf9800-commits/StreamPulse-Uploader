@echo off
cd /d "%~dp0"
where ollama >nul 2>nul
if errorlevel 1 (
 echo Install Ollama from https://ollama.com/download/windows and restart this window.
 start https://ollama.com/download/windows
 pause
 exit /b 1
)
ollama pull qwen2.5:7b
if errorlevel 1 goto fail
 echo Model ready. Start START.bat.
 pause
 exit /b 0
:fail
 echo Start Ollama and retry. Check your internet connection.
 pause
 exit /b 1
