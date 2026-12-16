@echo off
setlocal
python -B "%~dp0_Tools\artwork_pipeline.py" stage %*
set "result=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %result%
