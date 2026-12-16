@echo off
setlocal
cd /d "%~dp0%~1"
if errorlevel 1 goto :failed
set "VENV_PY=%CD%\.venv\Scripts\python.exe"
if not exist "%VENV_PY%" (
  py -3.12 -m venv .venv
  if errorlevel 1 (
    python -c "import sys,struct; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8" || goto :missing_python
    python -m venv .venv || goto :failed
  )
)
"%VENV_PY%" -c "import sys,struct; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8" || goto :missing_python
if not exist ".venv\rock-bottom-setup-v1.ok" (
  echo Setting up %~1. Keep this window open.
  if /I "%~1"=="meeting-minutes-extractor" (
    "%VENV_PY%" -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0 torchaudio==2.8.0 torchcodec==0.7.0 || goto :failed
    "%VENV_PY%" -m pip install -r requirements.txt -c windows-cpu-constraints.txt || goto :failed
  ) else (
    "%VENV_PY%" -m pip install -r requirements.txt || goto :failed
  )
  >".venv\rock-bottom-setup-v1.ok" echo OK
)
if /I "%~3"=="login" (
  ".venv\Scripts\hf.exe" auth login
  pause
  exit /b
)
if /I "%~1"=="meeting-minutes-extractor" (
  where ffmpeg >nul 2>nul
  if errorlevel 1 echo FFmpeg is missing. Install it before processing audio. See START HERE.txt.
)
"%VENV_PY%" -m streamlit run app.py --server.address=127.0.0.1 --server.port=%~2 --browser.gatherUsageStats=false
if errorlevel 1 goto :failed
exit /b 0

:missing_python
echo Install 64-bit Python 3.12, then reopen the launcher.
pause
exit /b 1

:failed
echo Setup or launch failed. See the error above and START HERE.txt.
pause
exit /b 1
