@echo off
setlocal
pushd "%~dp0"
set "PANTILT_PYTHON="
if exist "%~dp0.venv311\Scripts\python.exe" set "PANTILT_PYTHON=%~dp0.venv311\Scripts\python.exe"
if not defined PANTILT_PYTHON if exist "%~dp0.venv\Scripts\python.exe" set "PANTILT_PYTHON=%~dp0.venv\Scripts\python.exe"
if not defined PANTILT_PYTHON (
  echo Python environment missing. Activate Python 3.11 and run python demo.py from this folder.
  popd
  pause
  exit /b 1
)
echo Launching Stitch HUD from "%~dp0"
"%PANTILT_PYTHON%" "%~dp0demo.py" %*
set "PANTILT_EXIT=%ERRORLEVEL%"
popd
if not "%PANTILT_EXIT%"=="0" pause
exit /b %PANTILT_EXIT%
