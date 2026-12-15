@echo off
setlocal
set "ps=powershell.exe"
where.exe pwsh.exe >nul 2>&1 && set "ps=pwsh.exe"
pushd "%~dp0" || exit /b 1
:menu
echo.
echo   MADDEN 05 MODS
echo   1  Read the beginner guide
echo   2  Check all staged mods without installing
echo   3  Build launcher and setup from staged mods
echo   4  Build and test Gameplay code only
echo   5  Compare Gameplay files and fingerprints
echo   6  Open build folder
echo   7  Open numbered releases
echo   8  Package a new numbered release
echo   Q  Quit
choice /c 12345678Q /n /m "Choose 1-8 or Q: "
if errorlevel 9 goto done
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
start "" notepad.exe "START HERE.txt"
goto menu
:check
if not exist "Installer_Source\Local\Build\Madden05ModTool.exe" (
 echo Build the tools first with option 3.
 goto menu
)
"Installer_Source\Local\Build\Madden05ModTool.exe" plan --mods "%CD%" --profile Full
goto result
:build
call "Installer_Source\Compile.cmd"
goto result
:gameplay
"%ps%" -NoProfile -ExecutionPolicy Bypass -File "Gameplay\Build-Test.ps1"
goto result
:compare
"%ps%" -NoProfile -ExecutionPolicy Bypass -File "Installer_Source\CompareGameplay.ps1"
goto result
:buildfolder
start "" explorer.exe "%CD%\Installer_Source\Local\Build"
goto menu
:releases
start "" explorer.exe "%CD%\Installer_Source\Local\Releases"
goto menu
:release
echo Version from InstallerReleaseVersion.txt
type Installer_Source\InstallerReleaseVersion.txt
echo.
echo Uses staged files. Keeps only the newest three generated releases.
choice /c NY /m "Package this version"
if errorlevel 3 goto menu
if not errorlevel 2 goto menu
"%ps%" -NoProfile -ExecutionPolicy Bypass -File "Installer_Source\Pack.ps1"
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
