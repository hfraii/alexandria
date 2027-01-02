@echo off
title Alexandria: Handy-App fertigstellen
cd /d "%~dp0"
if exist "laufzeit\python.exe" goto eigen
py -3 werkzeuge\app_signieren.py fertigstellen
goto ende
:eigen
"laufzeit\python.exe" werkzeuge\app_signieren.py fertigstellen
:ende
pause
