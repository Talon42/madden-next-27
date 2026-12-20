@echo off
setlocal
pushd "%~dp0"
for /f "usebackq tokens=*" %%I in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%I"
if not defined VS exit /b 1
call "%VS%\VC\Auxiliary\Build\vcvars32.bat" || exit /b 1
if not exist "Build Output" mkdir "Build Output"
cl /nologo /std:c++17 /W4 /MT /EHsc /Fo"Build Output\Smoke.obj" /Fe"Build Output\mainapp.exe" Smoke.cpp user32.lib
set "ERR=%errorlevel%"
popd
exit /b %ERR%
