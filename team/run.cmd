@echo off
rem Runs one of the team's scripts with whatever Python this PC has.
rem   .team\run.cmd precheck.py --allow Source
rem It tries Python itself first, then the copy that comes with Unreal.
setlocal
set "PYTHONDONTWRITEBYTECODE=1"
set "OK=import sys; sys.exit(sys.version_info < (3, 9))"
if "%~1"=="" echo Name a script, like: .team\run.cmd usage.py& exit /b 2
py -3 -c "%OK%" >nul 2>&1 && (py -3 "%~dp0/"%* & exit /b)
python -c "%OK%" >nul 2>&1 && (python "%~dp0/"%* & exit /b)
for /d %%U in ("%USERPROFILE%\Epic Games\UE_*" "%ProgramFiles%\Epic Games\UE_*") do (
  for /d %%V in ("%%~U\Engine\Binaries\ThirdParty\Python3\*") do (
    if exist "%%~V\python.exe" ("%%~V\python.exe" "%~dp0/"%* & exit /b)
    if exist "%%~V\Win64\python.exe" ("%%~V\Win64\python.exe" "%~dp0/"%* & exit /b)
  )
)
echo No Python 3.9 or newer was found on this PC.
exit /b 1
