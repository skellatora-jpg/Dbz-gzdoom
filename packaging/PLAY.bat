@echo off
rem Red Ribbon Rebellion launcher - double-click to play.
cd /d "%~dp0"
set ENGINE=gzdoom.exe
if not exist "%ENGINE%" set ENGINE=uzdoom.exe
if not exist "%ENGINE%" (
  echo Could not find gzdoom.exe or uzdoom.exe in this folder.
  pause
  exit /b 1
)
start "" "%ENGINE%" -iwad freedoom2.wad -file dbz_boltgun.pk3 %*
