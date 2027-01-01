@echo off
setlocal
title Alexandria
cd /d "%~dp0"
set "PY="
set "PRUEF=import sys,sqlite3,ssl;sys.exit(sys.version_info<(3,10))"

if exist "laufzeit\python.exe" set PY="laufzeit\python.exe"
if defined PY goto start
py -3 -c "%PRUEF%" >nul 2>&1
if not errorlevel 1 set PY=py -3
if defined PY goto start
python -c "%PRUEF%" >nul 2>&1
if not errorlevel 1 set PY=python
if defined PY goto start
for %%P in ("%USERPROFILE%\miniconda3" "%USERPROFILE%\anaconda3" "%USERPROFILE%\miniforge3" "%LOCALAPPDATA%\miniconda3" "%ProgramData%\miniconda3" "%ProgramData%\anaconda3") do if exist "%%~P\python.exe" if not defined PY call :conda "%%~P\python.exe"
if defined PY goto start

echo.
echo   Alexandria braucht Python. Auf diesem PC wurde keines gefunden.
echo   Ich kann eine kleine, eigene Kopie (rund 11 MB) von python.org
echo   in den Ordner "laufzeit" laden. Am System wird nichts veraendert.
echo.
choice /c JN /m "  Jetzt laden"
if errorlevel 2 goto ende
powershell -NoProfile -ExecutionPolicy Bypass -File "werkzeuge\python_holen.ps1"
if errorlevel 1 goto fehler
set PY="laufzeit\python.exe"

:start
%PY% starten.py %*
if errorlevel 1 goto fehler
goto ende

:conda
"%~1" -c "%PRUEF%" >nul 2>&1
if not errorlevel 1 set PY="%~1"
exit /b 0

:fehler
echo.
echo   Alexandria wurde mit einem Fehler beendet. Die Meldung steht oben.
pause
:ende
endlocal
