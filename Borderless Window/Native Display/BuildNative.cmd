@echo off
setlocal
pushd "%~dp0"
for /f "usebackq tokens=*" %%I in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%I"
if not defined VS goto fail
call "%VS%\VC\Auxiliary\Build\vcvars32.bat" || goto fail
if not exist "Build Output" mkdir "Build Output"
if not defined MADDEN_DETOURS_ROOT set "MADDEN_DETOURS_ROOT=%CD%\..\Build Inputs\Detours401"
if not exist "..\Build Inputs" mkdir "..\Build Inputs"
if not exist "%MADDEN_DETOURS_ROOT%\src\detours.h" git clone --quiet --depth 1 --branch v4.0.1 https://github.com/microsoft/Detours.git "%MADDEN_DETOURS_ROOT%" || goto fail
set "DETOURS_SHA="
for /f %%I in ('git -C "%MADDEN_DETOURS_ROOT%" rev-parse HEAD') do set "DETOURS_SHA=%%I"
if /I not "%DETOURS_SHA%"=="e4bfd6b03e50de46b47abfbd1e46b384f0c5f833" goto fail
if not exist "%MADDEN_DETOURS_ROOT%\lib.X86\detours.lib" (
    pushd "%MADDEN_DETOURS_ROOT%\src" || goto fail
    nmake /nologo
    if errorlevel 1 (
        popd
        goto fail
    )
    popd
)
cl /I"%MADDEN_DETOURS_ROOT%\include" /nologo /std:c++17 /W4 /O2 /MT /EHsc /LD /Fo"Build Output\MaddenDisplay.obj" MaddenDisplay.cpp user32.lib ole32.lib windowscodecs.lib "%MADDEN_DETOURS_ROOT%\lib.X86\detours.lib" /link /DEF:MaddenDisplay.def /IMPLIB:"Build Output\MaddenDisplay.lib" /OUT:"Build Output\d3d9.dll"
if errorlevel 1 goto fail
rc /nologo /fo "Build Output\DisplaySettings.res" DisplaySettings.rc || goto fail
cl /nologo /std:c++17 /W4 /O2 /MT /EHsc /Fo"Build Output\DisplaySettings.obj" /Fe"Build Output\Madden 05 Display Settings.exe" DisplaySettings.cpp "Build Output\DisplaySettings.res" user32.lib /link /SUBSYSTEM:WINDOWS
set "ERR=%errorlevel%"
popd
exit /b %ERR%
:fail
popd
exit /b 1