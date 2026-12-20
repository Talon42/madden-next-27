@echo off
setlocal
set "ps=powershell.exe"
where.exe pwsh.exe >nul 2>&1 && set "ps=pwsh.exe"
pushd "%~dp0" || exit /b 1
set "TEMP=%CD%\Installer_Source\Test Outputs"
set "TMP=%TEMP%"
if not exist "%TEMP%" mkdir "%TEMP%"
:menu
echo.
echo   MADDEN 05 MODS
echo   1  Read the mod guide
echo   2  Check all staged mods without installing
echo   3  Build launcher and setup from staged mods
echo   4  Build and test the complete shared runtime
echo   5  Compare shared runtime fingerprints
echo   6  Open build folder
echo   7  Open numbered releases
echo   8  Package a new numbered release
echo   9  Stage database tables for installer
echo   0  Import database tables into a test build
echo   Q  Quit
choice /c 1234567890Q /n /m "Choose a number or Q: "
if errorlevel 11 goto done
if errorlevel 10 goto database_test
if errorlevel 9 goto database_stage
if errorlevel 8 goto release
if errorlevel 7 goto releases
if errorlevel 6 goto buildfolder
if errorlevel 5 goto compare
if errorlevel 4 goto gameplay
if errorlevel 3 goto build
if errorlevel 2 goto check
if errorlevel 1 goto guide
goto done
:guide
start "" notepad.exe "docs\MODS.md"
goto menu
:check
if not exist "Installer_Source\Build Outputs\Madden05ModTool.exe" (
 echo Build the tools first with option 3.
 goto menu
)
"%ps%" -NoProfile -ExecutionPolicy Bypass -File "Installer_Source\Build-FromStage.ps1" -PlanOnly
goto result
:build
"%ps%" -NoProfile -ExecutionPolicy Bypass -File "Installer_Source\Build-FromStage.ps1"
goto result
:gameplay
"%ps%" -NoProfile -ExecutionPolicy Bypass -File "Gameplay\Build-Test.ps1" -Release
goto result
:compare
"%ps%" -NoProfile -ExecutionPolicy Bypass -File "Installer_Source\Tools\CompareGameplay.ps1"
goto result
:buildfolder
start "" explorer.exe "%CD%\Installer_Source\Build Outputs"
goto menu
:releases
start "" explorer.exe "%CD%\Installer_Source\Releases"
goto menu
:database_stage
call "Database\_Stage Installer.cmd"
goto menu
:database_test
call "Database\_Test Import.cmd"
goto menu
:release
echo Version from InstallerReleaseVersion.txt
type Installer_Source\InstallerReleaseVersion.txt
echo.
echo Uses staged files. Keeps only the newest three generated releases.
choice /c NY /m "Package this version"
if errorlevel 3 goto menu
if not errorlevel 2 goto menu
"%ps%" -NoProfile -ExecutionPolicy Bypass -File "Installer_Source\Pack.ps1" -BuildOnly
:result
if errorlevel 1 (
 echo FAILED. Check the messages above. Older output may still exist.
) else (
 echo Done. Your installed game was left alone.
)
pause
goto menu
:done
popd
