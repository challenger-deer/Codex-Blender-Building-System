@echo off
setlocal
where python >nul 2>nul
if errorlevel 1 goto launcher
python -X utf8 "%~dp0installer_ui.py"
goto finish
:launcher
py -3 -X utf8 "%~dp0installer_ui.py"
:finish
if errorlevel 1 pause
