@echo off
setlocal
pushd "%~dp0"
set "framework=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319"
set "compiler=%framework%\csc.exe"
set "assets=%CD%\Local\BaselineAssets"
if defined MADDEN_BASELINE_ASSETS set "assets=%MADDEN_BASELINE_ASSETS%"
if not exist "%assets%\cover.png" goto missing
if not exist "%assets%\version.dll.bin" goto missing
if not exist Local\Build mkdir Local\Build
set "out=%CD%\Local\Build"
set "bundle=%out%\catalog-%RANDOM%-%RANDOM%.zip"
set "candidate=%out%\setup-%RANDOM%-%RANDOM%.exe"
"%compiler%" /nologo /target:winexe /platform:x86 /optimize+ /r:System.Web.Extensions.dll /out:"%out%\Play.exe" /win32manifest:Player.manifest Player.cs "..\Controller Config\Launcher\XboxConfig1.cs" || goto fail
call :build /target:exe /main:ModCli /out:"%out%\Madden05ModTool.exe" || goto fail
"%out%\Madden05ModTool.exe" bundle --mods "%CD%\.." --dest "%bundle%" || goto fail
call :build /target:winexe /main:Window /out:"%candidate%" /resource:"%bundle%",BundledMods.zip || goto fail
if /I not "%~1"=="build-only" "%out%\Madden05ModTool.exe" verify-bundle --setup "%candidate%" || goto fail
move /y "%candidate%" "%out%\Madden05Setup.exe" >nul || goto fail
del "%bundle%"
echo Built standalone installer and developer CLI in "%out%".
popd
exit /b 0
:build
"%compiler%" /nologo /optimize+ %* /r:System.Web.Extensions.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /resource:"%assets%\cover.png",cover.png /resource:"%out%\Play.exe",Play.exe /resource:"%assets%\version.dll.bin",version.dll /resource:version.json,version.json Window.cs Setup.cs Disc.cs ModInstall.cs ModCli.cs ModPlanner.cs ModOperations.cs EaBigArchive.cs BundledCatalog.cs
exit /b %errorlevel%
:missing
echo Missing local baseline assets. See Installer_Source\README.md.
:fail
if defined candidate if exist "%candidate%" del "%candidate%"
if defined bundle if exist "%bundle%" del "%bundle%"
popd
exit /b 1
