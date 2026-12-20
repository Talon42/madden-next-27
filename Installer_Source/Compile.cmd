@echo off
setlocal
pushd "%~dp0"
if not exist "Build Outputs" mkdir "Build Outputs"
set "TEMP=%CD%\Build Outputs"
set "TMP=%TEMP%"
if exist "..\Database\_tables.json" if not defined MADDEN_DATABASE_CATALOG_RESOLVED (
 powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build-FromStage.ps1"
 if errorlevel 1 goto fail
 popd
 exit /b 0
)
set "framework=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319"
set "compiler=%framework%\csc.exe"
set "assets=%CD%\Build Inputs\Baseline Assets"
if defined MADDEN_BASELINE_ASSETS set "assets=%MADDEN_BASELINE_ASSETS%"
if not exist "%assets%\cover.png" goto missing
if not exist "%assets%\version.dll.bin" goto missing
set "patch=%assets%\patch.exe"
if defined MADDEN_OFFICIAL_PATCH set "patch=%MADDEN_OFFICIAL_PATCH%"
if not exist "%patch%" goto missing
if not exist "%assets%\vc_redist.x86.exe" goto missing
set "catalog=%CD%\.."
if defined MADDEN_MOD_CATALOG set "catalog=%MADDEN_MOD_CATALOG%"
if not exist "Build Outputs" mkdir "Build Outputs"
set "out=%CD%\Build Outputs"
set "bundle=%out%\catalog-%RANDOM%-%RANDOM%.zip"
set "candidate=%out%\setup-%RANDOM%-%RANDOM%.exe"
"%compiler%" /nologo /target:winexe /platform:x86 /optimize+ /r:System.Web.Extensions.dll /out:"%out%\MaddenNext27.exe" /win32icon:MaddenNext27.ico /win32manifest:Player.manifest Player.cs XidiRuntime.cs || goto fail
call :build /target:exe /main:ModCli /out:"%out%\Madden05ModTool.exe" || goto fail
"%out%\Madden05ModTool.exe" bundle --mods "%catalog%" --dest "%bundle%" || goto fail
call :build /target:winexe /main:Window /out:"%candidate%" /resource:"%bundle%",BundledMods.zip || goto fail
"%out%\Madden05ModTool.exe" verify-bundle --setup "%candidate%" || goto fail
move /y "%candidate%" "%out%\MaddenNext27_Installer.exe" >nul || goto fail
del "%bundle%"
echo Built standalone installer and developer CLI in "%out%".
popd
exit /b 0
:build
"%compiler%" /nologo /optimize+ %* /r:System.Web.Extensions.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /resource:"%assets%\cover.png",cover.png /resource:"%out%\MaddenNext27.exe",MaddenNext27.exe /resource:InstallerReleaseVersion.txt,InstallerReleaseVersion.txt /resource:"%assets%\version.dll.bin",version.dll /resource:version.json,version.json /resource:"%patch%",OfficialPatch6.exe /resource:"%assets%\vc_redist.x86.exe",MaddenNext27.VCRuntime.x86.exe XidiRuntime.cs Window.cs Setup.cs Disc.cs ModInstall.cs ModCli.cs ModPlanner.cs ModOperations.cs EaBigArchive.cs BundledCatalog.cs
exit /b %errorlevel%
:missing
echo Missing local baseline assets, including the pinned Microsoft x86 runtime. See Installer_Source\README.md.
:fail
if defined candidate if exist "%candidate%" del "%candidate%"
if defined bundle if exist "%bundle%" del "%bundle%"
popd
exit /b 1
