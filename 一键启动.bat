@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
if not exist ".venv\Scripts\python.exe" (
 echo 请先运行 首次准备.bat，也可以直接双击离线工作台.html
 if not "%PF_SILENT%"=="1" pause
 exit /b 1
)
".venv\Scripts\python.exe" "01_项目源码\launch.py" %*
if errorlevel 1 (
 if not "%PF_SILENT%"=="1" pause
 exit /b 1
)
exit /b 0
