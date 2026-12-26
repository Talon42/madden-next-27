@echo off
setlocal
python -B "%~dp0_Tools\export_originals.py" --export-next-to "%~dp0." %*
set "result=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %result%
