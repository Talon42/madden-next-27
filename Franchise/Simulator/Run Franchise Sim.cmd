@echo off
setlocal
set "PY=C:\Python314\python.exe"
set "DRIVER=%~dp0Tools\career_simulator.py"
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
echo 2. Remaining career (Reg/Post only, 30-season cap) from the franchise open at Training Camp.
echo 3. Resume the most recent unfinished run.
echo 4. Lean career - save only Training Camp, Regular Season and Postseason.
echo 5. Lean 15-season run - save Week 1 and Postseason only; stop after the 15th postseason.
choice /C 12345 /N /M "Choose 1, 2, 3, 4, or 5: "
if errorlevel 5 goto lean15
if errorlevel 4 goto lean
if errorlevel 3 goto resume
if errorlevel 2 goto career
if not errorlevel 1 exit /b 1
call :pick_run
set "NEW_MODE=--seasons 1 --detail all"
goto launch_new
:career
call :pick_run
set "NEW_MODE=--detail reg-post --stop-before-final-offseason"
goto launch_new
:lean
call :pick_run
set "NEW_MODE=--detail lean"
goto launch_new
:lean15
call :pick_run
set "NEW_MODE=--detail reg-post --seasons 15 --stop-before-final-offseason"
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
set "RUN=%~dp0Run Data\Runs\Run-%STAMP%-%RANDOM%"
exit /b 0
