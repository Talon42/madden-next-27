@echo off
setlocal
set "where=%~dp0."
set "art=%MADDEN_ARTWORK_ROOT%"
if defined art goto verify
set "art=%where%"
:find
if exist "%art%\TextureIndex.json" goto verify
for %%I in ("%art%\..") do set "parent=%%~fI"
for %%I in ("%art%") do set "current=%%~fI"
if /i "%parent%"=="%current%" goto fallback
set "art=%parent%"
goto find
:fallback
set "art=F:\Madden 05\Madden Mods\Artwork"
if exist "%art%\TextureIndex.json" goto verify
set "art="
set /p "art=Enter the path to your Madden Mods Artwork folder: "
set "art=%art:"=%"
:verify
if not exist "%art%\TextureIndex.json" goto missing
python -B "%art%\_Tools\export_originals.py" franchise-newspaper-art --destination "%where%" %*
if errorlevel 1 goto failed
exit /b 0
:missing
echo Artwork index not found. Set MADDEN_ARTWORK_ROOT or enter the Artwork folder.
:failed
pause
exit /b 1
