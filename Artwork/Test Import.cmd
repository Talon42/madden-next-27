@echo off
setlocal
set "game=%~1"
if not defined game set /p "game=Enter the full path of your closed Madden test installation: "
if not defined game exit /b 1
if "%~2"=="--yes" goto unattended
python -B "%~dp0_Tools\artwork_pipeline.py" test-import --game "%game%"
set "result=%ERRORLEVEL%"
pause
exit /b %result%
:unattended
python -B "%~dp0_Tools\artwork_pipeline.py" test-import --game "%game%" --yes
exit /b %ERRORLEVEL%
