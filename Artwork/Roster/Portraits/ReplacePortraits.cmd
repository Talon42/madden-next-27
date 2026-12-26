@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
py -3 -B "%~dp0..\..\..\Rosters\Portraits\replace_portraits.py" %*
if errorlevel 1 pause
