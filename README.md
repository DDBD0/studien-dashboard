# Studien-Dashboard

Prototyp aus dem Portfolio „Objektorientierte und funktionale Programmierung mit Python“ (DLBDSOOFPP01_D, IU Internationale Hochschule).

Das Dashboard überwacht zwei Ziele für das Bachelorstudium Cyber Security:

1. **Studiendauer:** Abschluss innerhalb von 36 Monaten. Angezeigt werden erreichte ECTS, das Soll zum Stichtag, das bisherige Tempo und das daraus hochgerechnete Abschlussdatum.
2. **Abschlussnote:** ECTS-gewichteter Schnitt von 2,0 oder besser. Angezeigt werden der aktuelle Schnitt und der Restschnitt, der in den noch offenen benoteten Modulen nötig ist.

Beim ersten Start legt das Programm die Beispieldaten aus der Skizze von Phase 1 an (Stand 01.10.2026).

## Start unter Windows

Voraussetzung ist Python 3.11 oder neuer (entwickelt mit Python 3.15) von [python.org](https://www.python.org/downloads/).

Doppelklick auf `start_windows.bat`. Das Skript legt beim ersten Start eine virtuelle Umgebung an, installiert die Pakete und öffnet das Dashboard im Browser.

## Start von Hand

Windows (Eingabeaufforderung oder PowerShell, im Projektordner):

```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

macOS/Linux:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Das Dashboard öffnet sich unter http://localhost:8501. Beenden mit Strg+C im Terminal.

## Bedienung

- **Stichtag** (linke Seitenleiste): Bezugstag für Soll, Tempo und Prognose. Er kann nicht vor dem letzten erfassten Ergebnis liegen. Mit dem 01.10.2026 zeigen die Karten genau die Kennzahlen der Skizze.
- **Daten erfassen** (zweiter Reiter): Module anlegen, Prüfungen anmelden und Ergebnisse eintragen. Ungültige Eingaben, etwa ein schon vergebenes Kürzel oder eine Note bei einer unbenoteten Leistung, werden mit einer Meldung abgelehnt.
- **Zurücksetzen:** Programm beenden und die Datei `studium.db` löschen. Beim nächsten Start werden die Beispieldaten neu angelegt.

## Tests

```
.venv\Scripts\python -m pytest        # macOS/Linux: .venv/bin/python -m pytest
```

Die 45 Tests prüfen die Kennzahlen gegen die Werte der Skizze, das Speichern und Laden, die Validierung der Eingaben und das Verhalten bei veränderten Datenbankinhalten.

## Aufbau

```
app.py                      DashboardApp: erzeugt und verbindet alle Teile (Composition Root)
studien_dashboard/
    views.py                DashboardView und ErfassungView (Streamlit)
    diagramme.py            DiagrammFabrik (Plotly)
    controller.py           DashboardController: Anwendungsfälle
    service.py              KennzahlenService und das Ergebnisobjekt Kennzahlen
    repository.py           StudienRepository (abstrakt) und SqliteStudienRepository
    beispieldaten.py        Beispieldaten der Skizze
    domain.py               Fachklassen aus dem UML-Klassendiagramm
tests/                      pytest-Tests
uml/                        Klassendiagramme (SVG/PNG) und das Skript, das sie zeichnet
```

Die Abhängigkeiten zeigen immer nach innen: Die Views kennen den Controller, der Controller kennt Service, Repository und Fachklassen, und die Fachklassen kennen weder Oberfläche noch Datenbank. Die Daten liegen in einer lokalen SQLite-Datei; ein Datenbankserver oder eine Internetverbindung ist nach der Installation nicht nötig.
