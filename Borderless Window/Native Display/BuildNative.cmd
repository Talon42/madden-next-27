@echo off
setlocal
pushd "%~dp0"
for /f "usebackq tokens=*" %%I in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%I"
if not defined VS exit /b 1
call "%VS%\VC\Auxiliary\Build\vcvars32.bat" || exit /b 1
if not exist bin mkdir bin
cl /nologo /W4 /O2 /MT /EHsc /LD /Fobin\MaddenDisplay.obj MaddenDisplay.cpp user32.lib /link /DEF:MaddenDisplay.def /OUT:bin\d3d9.dll
set "ERR=%errorlevel%"
popd
exit /b %ERR%
