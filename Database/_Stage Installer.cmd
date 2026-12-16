@echo off
setlocal
python -B "%~dp0Tools\database_tables.py" stage %*
set "result=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %result%
