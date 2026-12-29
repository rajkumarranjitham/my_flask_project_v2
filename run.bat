@echo off
setlocal
set "PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo Project virtual environment not found: "%PYTHON%"
    echo Configure the workspace environment and install requirements first.
    exit /b 1
)
"%PYTHON%" "%~dp0app.py"
