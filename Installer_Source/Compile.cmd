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
"%compiler%" /nologo /target:winexe /optimize+ /r:System.Web.Extensions.dll /out:"%out%\Play.exe" /win32manifest:Player.manifest Player.cs || goto fail
call :build /target:winexe /main:Window /out:"%out%\Madden05Setup.exe" || goto fail
call :build /target:exe /main:ModCli /out:"%out%\Madden05ModTool.exe" || goto fail
echo Built installer and CLI in "%out%".
popd
exit /b 0
:build
"%compiler%" /nologo /optimize+ %* /r:System.Web.Extensions.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /resource:"%assets%\cover.png",cover.png /resource:"%out%\Play.exe",Play.exe /resource:"%assets%\version.dll.bin",version.dll /resource:version.json,version.json Window.cs Setup.cs Disc.cs ModInstall.cs ModCli.cs ModPlanner.cs ModOperations.cs EaBigArchive.cs
exit /b %errorlevel%
:missing
echo Missing local baseline assets. See Installer_Source\README.md.
:fail
popd
exit /b 1
