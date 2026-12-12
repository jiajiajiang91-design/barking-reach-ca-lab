@echo off
chcp 65001 >nul
cd /d "%~dp0lab"
"D:\anaconda3\python.exe" -X utf8 -I lab_server.py
pause
