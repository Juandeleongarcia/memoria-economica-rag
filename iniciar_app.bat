@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title La Memoria Economica - Ollama local
rem El iniciador comprueba Ollama y precarga qwen3.5:4b sin descargar recursos.
if not exist ".venv\Scripts\python.exe" (
  echo No se encuentra el entorno virtual del proyecto.
  echo Consulta las instrucciones de README.md. No se instalara nada automaticamente.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -B "scripts\iniciar_app.py" %*
if errorlevel 1 (
  echo.
  echo La aplicacion no ha podido iniciarse. Revisa el mensaje anterior.
  pause
)
endlocal
