@echo off
python -B "%~dp0_Tools\export_originals.py" --export-next-to "%~dp0." %*
exit /b %errorlevel%
