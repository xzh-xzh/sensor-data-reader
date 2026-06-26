@echo off
cd /d "%~dp0"
"D:\xzh\anaconda3\envs\gui\python.exe" -m PyInstaller --noconfirm --clean "传感器数据读取.spec"
pause
