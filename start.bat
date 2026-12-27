@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH="
set "PYTHONHOME="
set "PYTHONNOUSERSITE=1"
set "PYTHONUTF8=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "V=.venv3\Scripts\python.exe"
if exist "%V%" goto setup
py -3.13 -m venv .venv3 2>nul
if not exist "%V%" python -m venv .venv3
if not exist "%V%" goto fail
:setup
"%V%" -c "from importlib.metadata import version; from pathlib import Path; import sys; sys.exit(0 if all(version(k)==v for k,v in (s.split('==') for s in Path('requirements.txt').read_text().splitlines() if s.strip())) else 1)" 2>nul
if errorlevel 1 (
    "%V%" -m pip install -r requirements.txt
    if errorlevel 1 goto fail
)
if /I "%~1"=="test" (
    "%V%" check.py
    if errorlevel 1 goto fail
    exit /b 0
)
"%V%" -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup or execution failed. Use 64-bit Python 3.13 and check the errors above.
if /I not "%~1"=="test" pause
exit /b 1
