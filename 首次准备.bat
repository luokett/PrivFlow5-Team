@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
python -c "import sys,struct; sys.exit(0 if sys.version_info[:2]==(3,11) and struct.calcsize('P')==8 else 1)" || goto version
if not exist ".venv\Scripts\python.exe" python -m venv .venv || goto fail
".venv\Scripts\python.exe" -c "import sys,struct; sys.exit(0 if sys.version_info[:2]==(3,11) and struct.calcsize('P')==8 else 1)" || goto version
".venv\Scripts\python.exe" -m pip --version >nul 2>&1
if errorlevel 1 (
 ".venv\Scripts\python.exe" -m ensurepip --default-pip || goto fail
)
if exist "08_现场演示与部署\wheels\verified.txt" (
 ".venv\Scripts\python.exe" -m pip install --no-index --require-hashes --find-links="08_现场演示与部署\wheels" -r "01_项目源码\requirements-win311.txt" || goto fail
) else (
 ".venv\Scripts\python.exe" -m pip install --only-binary=:all: --require-hashes -r "01_项目源码\requirements-win311.txt" || goto fail
)
".venv\Scripts\python.exe" -m pip check || goto fail
".venv\Scripts\python.exe" "08_现场演示与部署\prepare.py" || goto fail
echo 准备完成。下一步双击一键启动。
if not "%PF_SILENT%"=="1" pause
exit /b 0
:version
echo 需要能通过 python 命令调用 Windows x64 Python 3.11。
:fail
echo 准备失败。请核对版本、磁盘空间、网络和校验记录。
if not "%PF_SILENT%"=="1" pause
exit /b 1
