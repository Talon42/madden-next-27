@echo off
setlocal
"C:\Python314\python.exe" -B "%~dp0full_simulator.py" --summarize %*
pause
