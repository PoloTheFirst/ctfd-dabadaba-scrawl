@echo off
setlocal
set /p CONFIRM="Clear portable config and logs in '%~dp0'? Downloaded archives are kept. [y/N]: "
if /I not "%CONFIRM%"=="Y" (
  echo Cancelled.
  exit /b 0
)
if exist "%~dp0config" rmdir /S /Q "%~dp0config"
if exist "%~dp0logs" rmdir /S /Q "%~dp0logs"
echo Cleared portable config and logs.
