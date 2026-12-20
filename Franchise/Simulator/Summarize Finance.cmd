@echo off
setlocal
"C:\Python314\python.exe" -B "%~dp0Tools\full_simulator.py" --summarize %*
pause
