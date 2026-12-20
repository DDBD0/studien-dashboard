"""Startpunkt des Studien-Dashboards.

Start:  streamlit run app.py

DashboardApp ist die Composition Root: Hier werden Repository, Service,
Controller und Views erzeugt und miteinander verbunden. Nur an dieser Stelle
wird festgelegt, dass die Daten in SQLite gespeichert werden.
"""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

import streamlit as st

from studien_dashboard.beispieldaten import Beispieldaten
from studien_dashboard.controller import DashboardController
from studien_dashboard.domain import Student, Validierungsfehler
from studien_dashboard.repository import SqliteStudienRepository
from studien_dashboard.service import KennzahlenService
from studien_dashboard.views import MELDUNG, DashboardView, ErfassungView

DATENBANK = Path(__file__).with_name("studium.db")


def _fruehester_stichtag(student: Student) -> date:
    """Studienbeginn oder, falls später, der Termin des zuletzt bewerteten Versuchs.

    Die Kennzahlen zählen alle erfassten Ergebnisse. Ein Stichtag davor würde
    Ergebnisse aus der Zukunft mitzählen und ist deshalb nicht wählbar.
    """
    termine = [v.pruefungstermin for m in student.studiengang.alle_module() for v in m.pruefungsleistung.versuche
               if v.status.ist_bewertet and v.pruefungstermin is not None]
    return max([student.studienbeginn, *termine])


@st.cache_resource
def _controller_erstellen() -> DashboardController:
    """Erzeugt den Controller einmal pro Programmstart.

    Streamlit führt dieses Skript bei jeder Eingabe neu aus. Durch
    st.cache_resource bleibt der Controller mit den geladenen Fachobjekten
    erhalten. Ist die Datenbank leer, werden die Beispieldaten aus der Skizze
    von Phase 1 angelegt.
    """
    controller = DashboardController(KennzahlenService(), SqliteStudienRepository(DATENBANK))
    if controller.student is None:
        controller.student_anlegen(Beispieldaten.erstellen())
    return controller


class DashboardApp:
    """Baut die Anwendung zusammen und zeigt Dashboard und Erfassung an."""

    def __init__(self) -> None:
        self._controller = _controller_erstellen()
        self._dashboard_view = DashboardView()
        self._erfassung_view = ErfassungView()

    def starten(self) -> None:
        student = self._controller.student
        if student is None:                      # nur möglich, wenn das Neuladen fehlschlug
            st.error("Die Studiendaten konnten nicht geladen werden.")
            return
        frueheste = _fruehester_stichtag(student)
        stichtag = st.sidebar.date_input(
            "Stichtag", value=max(date.today(), frueheste), min_value=frueheste, format="DD.MM.YYYY",
            help="Bezugstag für Soll, Tempo und Prognose. Er kann nicht vor dem letzten erfassten Ergebnis liegen.")
        st.sidebar.caption(f"Daten: {DATENBANK.name}")
        if MELDUNG in st.session_state:
            st.success(st.session_state.pop(MELDUNG))

        dashboard_tab, erfassung_tab = st.tabs(["Dashboard", "Daten erfassen"])
        with dashboard_tab:
            self._dashboard_view.anzeigen(self._controller.lade_dashboard_daten(stichtag), student)
        with erfassung_tab:
            self._erfassung_view.anzeigen(self._controller)


def main() -> None:
    st.set_page_config(page_title="Studien-Dashboard", layout="wide")
    try:
        app = DashboardApp()
    except (Validierungsfehler, sqlite3.Error) as fehler:
        st.error(f"Die Datei {DATENBANK.name} konnte nicht geladen werden: {fehler}")
        st.info(f"Zum Zurücksetzen das Programm beenden und {DATENBANK.name} löschen. "
                "Beim nächsten Start werden die Beispieldaten neu angelegt.")
        return
    app.starten()


if __name__ == "__main__":
    main()
