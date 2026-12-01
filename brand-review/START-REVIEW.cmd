@echo off
setlocal
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js is required to run the local review server.
  pause
  exit /b 1
)
node "%~dp0review-server.js"
if errorlevel 1 (
  echo.
  echo The review server could not start. See the error above.
  pause
  exit /b 1
)
