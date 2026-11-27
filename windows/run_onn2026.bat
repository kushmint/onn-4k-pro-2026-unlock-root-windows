@echo off
rem onn 4K Pro 2026 - unlock and root : Windows launcher
rem Puts the bundled adb/erofs/secilc and Python on PATH, then starts the guide.
setlocal enableextensions
set "HERE=%~dp0"
set "PATH=%HERE%bin;%HERE%python;%PATH%"
set "PY=%HERE%python\python.exe"
set "APP=%HERE%app\onn2026.py"
set "NDK=%HERE%ndk\android-ndk-r28c"

if not exist "%PY%" (
  echo [error] Bundled Python is missing: %PY%
  echo         Re-extract the zip, keeping the folder structure intact.
  echo.
  pause
  exit /b 1
)

rem Fetch the Android NDK into the bundle on first run (one-time, large download).
if not exist "%NDK%\source.properties" (
  echo The Android build tools ^(NDK r28c^) are needed once and are not in this zip.
  echo They will be downloaded now into: %HERE%ndk
  echo.
  "%PY%" "%HERE%app\fetch_ndk.py" --dest "%HERE%ndk"
  if errorlevel 1 (
    echo.
    echo [error] NDK download failed. Check your internet connection and run this again.
    pause
    exit /b 1
  )
)

rem No argument: run the full guided walkthrough. Any argument: pass straight through.
if "%~1"=="" (
  "%PY%" "%APP%" guide --ndk "%NDK%"
) else (
  "%PY%" "%APP%" %*
)

echo.
echo The guide has exited. You can close this window.
pause
