@echo off
setlocal
cd /d "%~dp0"

:: Executa o script principal de auditoria
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py %*
) else (
    python main.py %*
)

exit /b %ERRORLEVEL%
