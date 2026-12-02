@echo off
cd /d "%~dp0"
echo Running Backend Pytest Suite ...
call .\.venv\Scripts\activate.bat
.\.venv\Scripts\pytest.exe backend\tests -v
pause
