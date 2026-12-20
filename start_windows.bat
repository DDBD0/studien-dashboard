@echo off
rem Startet das Studien-Dashboard unter Windows (Doppelklick genuegt).
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Virtuelle Umgebung wird angelegt ...
    py -3 -m venv .venv 2>nul || python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo Python wurde nicht gefunden. Bitte Python 3.11 oder neuer von python.org installieren.
    pause
    exit /b 1
)

echo Pakete werden geprueft und bei Bedarf installiert (beim ersten Start etwa 1 bis 2 Minuten) ...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 (
    echo Die Installation ist fehlgeschlagen. Bitte Internetverbindung und Python-Version (mindestens 3.11) pruefen.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m streamlit run app.py
