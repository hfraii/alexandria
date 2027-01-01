"""Startpunkt für "Alexandria starten.bat". Funktioniert auch mit dem eingebetteten Python aus laufzeit/."""
import os, sys
ORT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ORT)
os.chdir(ORT)
from alexandria.__main__ import main
main()
