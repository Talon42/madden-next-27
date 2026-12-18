@echo off
setlocal
set "PY=C:\Python314\python.exe"
set "DRIVER=%~dp0full_simulator.py"
if not exist "%PY%" (
  echo Python is missing at "%PY%".
  pause
  exit /b 1
)
if not "%~1"=="" (
  "%PY%" -B "%DRIVER%" %*
  if errorlevel 1 goto recovery
  goto done
)
echo 1. One-season check from the franchise open at Training Camp, with every offseason checkpoint.
echo 2. Remaining career from the franchise open at Training Camp, with detailed offseason checkpoints in selected years.
echo 3. Resume the most recent unfinished run.
choice /C 123 /N /M "Choose 1, 2, or 3: "
if errorlevel 3 goto resume
if errorlevel 2 goto career
if not errorlevel 1 exit /b 1
call :pick_run
set "NEW_MODE=--seasons 1 --detail all"
goto launch_new
:career
call :pick_run
set "NEW_MODE=--detail selected"
:launch_new
"%PY%" -B "%DRIVER%" --run "%RUN%" %NEW_MODE%
if errorlevel 1 goto recovery
goto done
:recovery
echo.
choice /C 12 /N /M "Press 1 to resume or 2 to exit: "
if errorlevel 2 exit /b 0
if not errorlevel 1 exit /b 1
:resume
if defined RUN (
  if not exist "%RUN%\state.json" if defined NEW_MODE goto launch_new
  "%PY%" -B "%DRIVER%" --run "%RUN%" --resume
) else (
  "%PY%" -B "%DRIVER%" --resume
)
if errorlevel 1 goto recovery
:done
pause
exit /b 0
:pick_run
for /f %%T in ('powershell.exe -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "STAMP=%%T"
set "RUN=%~dp0Local\MaddenRuns\Runs\Run-%STAMP%-%RANDOM%"
exit /b 0
