@echo off
setlocal
set "game=%~1"
if not defined game set /p "game=Enter the full path of your closed Madden test installation: "
if not defined game exit /b 1
if "%~2"=="--yes" goto noninteractive
python -B "%~dp0Tools\database_tables.py" test-import --game "%game%"
set "result=%ERRORLEVEL%"
pause
exit /b %result%
:noninteractive
python -B "%~dp0Tools\database_tables.py" test-import --game "%game%" --yes %3 %4
exit /b %ERRORLEVEL%
