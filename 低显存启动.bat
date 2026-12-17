@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "PF_LAYERS_QWEN=16"
set "PF_LAYERS_MINI=12"
call ".\一键启动.bat" %*
exit /b %ERRORLEVEL%
