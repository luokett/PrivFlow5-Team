@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" "01_项目源码\verify_results.py" || goto fail
 ".venv\Scripts\python.exe" "01_项目源码\team_verify.py" || goto fail
) else (
 python "01_项目源码\verify_results.py" || goto fail
 python "01_项目源码\team_verify.py" || goto fail
)
echo 已核对三角色和五角色实测记录、任务覆盖、字段、计分及概率实验。未调用模型。
if not "%PF_SILENT%"=="1" pause
exit /b 0
:fail
echo 未通过。请查看上方提示，核对 Python 环境与数据文件版本。
if not "%PF_SILENT%"=="1" pause
exit /b 1
