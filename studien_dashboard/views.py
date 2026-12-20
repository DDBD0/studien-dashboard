"""Oberfläche des Dashboards (Streamlit).

DashboardView zeigt die Kennzahlen in fünf Bereichen wie in der Skizze aus
Phase 1. ErfassungView enthält die Formulare zum Eintragen neuer Daten. Beide
Views rechnen nichts selbst: Kennzahlen kommen aus dem Kennzahlen-Objekt,
Änderungen laufen über den DashboardController.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from html import escape

import streamlit as st

from .controller import DashboardController
from .diagramme import BLAU, DiagrammFabrik
from .domain import (
    NOTENSKALA,
    Modul,
    Modulstatus,
    Notenziel,
    Pruefungsform,
    Pruefungsleistung,
    Student,
    Validierungsfehler,
    Versuchsstatus,
    Zeitziel,
    Zielstatus,
)
from .service import Kennzahlen

MELDUNG = "meldung"          # Schlüssel in st.session_state für Erfolgsmeldungen


# Formatierung für die Anzeige
def _zahl(wert: Decimal | None, stellen: int = 2) -> str:
    return "–" if wert is None else f"{wert:.{stellen}f}".replace(".", ",")


def _monat(tag: date | None) -> str:
    return "–" if tag is None else tag.strftime("%m/%Y")


def _datum(tag: date | None) -> str:
    return "–" if tag is None else tag.strftime("%d.%m.%Y")


def _restschnitt(wert: Decimal | None) -> str:
    """Restschnitt außerhalb der Notenskala als Klartext statt als Zahl."""
    if wert is not None and wert < Decimal("1.0"):
        return "nicht mehr erreichbar"
    if wert is not None and wert > Decimal("4.0"):
        return "jede bestandene Note reicht"
    return _zahl(wert)


def _balken(anteil: float, marke: float) -> str:
    """Fortschrittsbalken mit senkrechter Marke (Soll bzw. Zielnote), Werte von 0 bis 1."""
    anteil, marke = max(0.0, min(1.0, anteil)), max(0.0, min(1.0, marke))
    return (
        '<div style="position:relative;height:14px;margin:6px 0 10px;border:1px solid rgba(128,128,128,.6);'
        'background:rgba(128,128,128,.15)">'
        f'<div style="width:{anteil:.1%};height:100%;background:{BLAU}"></div>'
        f'<div style="position:absolute;left:{marke:.1%};top:-5px;width:3px;height:22px;'
        'background:currentColor;transform:translateX(-1px)"></div></div>'
    )


def _status(status: Zielstatus) -> str:
    """Status als umrandetes Textfeld; ohne Farbe eindeutig lesbar."""
    return (f'<span style="float:right;border:2px solid currentColor;padding:2px 10px;font-weight:700">'
            f'{escape(status.value.upper())}</span>')


def _fakten(paare: list[tuple[str, str]]) -> str:
    zellen = "".join(f'<div><div style="opacity:.75">{escape(k)}</div><div style="font-weight:700">'
                     f'{escape(v)}</div></div>' for k, v in paare)
    return f'<div style="display:flex;gap:28px;flex-wrap:wrap">{zellen}</div>'


def _letzter_versuch(modul: Modul) -> tuple[date | None, Decimal | None, int]:
    versuche = modul.pruefungsleistung.versuche
    if not versuche:
        return None, None, 0
    return versuche[-1].pruefungstermin, versuche[-1].note, len(versuche)


def _zeile(nummer: int, modul: Modul) -> dict[str, str | int]:
    termin, note, anzahl = _letzter_versuch(modul)
    form = modul.pruefungsleistung.form.value
    return {
        "Sem.": nummer,
        "Modul": modul.titel,
        "ECTS": modul.ects,
        "Prüfungsform": form if modul.pruefungsleistung.benotet else f"{form} (unbenotet)",
        "Status": modul.status.value,
        "Termin": _datum(termin),
        "Note": _zahl(note, 1),
        "Versuch": f"{anzahl}/{Pruefungsleistung.MAX_VERSUCHE}",
    }


class DashboardView:
    """Zeigt Zielkarten, Diagramme und Modultabelle auf einer Seite."""

    def anzeigen(self, daten: Kennzahlen, student: Student) -> None:
        """Zeichnet Kopfzeile, Zielkarten, Diagramme und Tabelle."""
        sg = student.studiengang
        st.title("Studien-Dashboard")
        st.caption(f"{sg.abschluss.value} {sg.bezeichnung} · Beginn {_datum(student.studienbeginn)} · "
                   f"Stand {_datum(daten.stichtag)}")

        zeitziel = next((z for z in student.ziele if isinstance(z, Zeitziel)), None)
        notenziel = next((z for z in student.ziele if isinstance(z, Notenziel)), None)

        links, rechts = st.columns(2)
        with links, st.container(border=True):
            self._zeitkarte(daten, zeitziel)
        with rechts, st.container(border=True):
            self._notenkarte(daten, notenziel)

        links, rechts = st.columns(2)
        with links, st.container(border=True):
            st.subheader("Studienfortschritt (kumulierte ECTS)")
            st.plotly_chart(DiagrammFabrik.fortschritt(daten, student), width="stretch")
        with rechts, st.container(border=True):
            st.subheader("Noten je Modul")
            if sg.benotete_module():
                st.plotly_chart(DiagrammFabrik.noten(student, notenziel.zielnote if notenziel else None),
                                width="stretch")
            else:
                st.info("Noch keine benoteten Module.")

        with st.container(border=True):
            st.subheader("Aktuelles Semester und letzte Ergebnisse")
            st.dataframe(self._tabelle(student), hide_index=True, width="stretch")
            with st.expander("Alle Module anzeigen"):
                alle = [_zeile(s.nummer, m) for s in sg.semester for m in s.module]
                st.dataframe(alle, hide_index=True, width="stretch")

    @staticmethod
    def _zeitkarte(daten: Kennzahlen, ziel: Zeitziel | None) -> None:
        if ziel is None:
            st.info("Kein Zeitziel festgelegt.")
            return
        status = daten.zielstatus[ziel.bezeichnung]
        st.markdown(f"{_status(status)}**Ziel 1: {escape(ziel.bezeichnung)}**", unsafe_allow_html=True)
        st.markdown(f'<span style="font-size:2.4rem;font-weight:700">{daten.erreichte_ects}</span>'
                    f' / {daten.gesamt_ects} ECTS', unsafe_allow_html=True)
        st.markdown(_balken(daten.erreichte_ects / daten.gesamt_ects, daten.soll_ects / daten.gesamt_ects),
                    unsafe_allow_html=True)
        st.markdown(_fakten([("Soll zum Stichtag", f"{daten.soll_ects} ECTS"),
                             ("Tempo", f"{_zahl(daten.tempo, 1)} ECTS/Monat"),
                             ("Prognose", _monat(daten.prognose)),
                             ("Ziel", _monat(daten.zieltermin))]), unsafe_allow_html=True)

    @staticmethod
    def _notenkarte(daten: Kennzahlen, ziel: Notenziel | None) -> None:
        if ziel is None:
            st.info("Kein Notenziel festgelegt.")
            return
        status = daten.zielstatus[ziel.bezeichnung]
        st.markdown(f"{_status(status)}**Ziel 2: {escape(ziel.bezeichnung)}**", unsafe_allow_html=True)
        st.markdown(f'<span style="font-size:2.4rem;font-weight:700">{_zahl(daten.notendurchschnitt)}</span>'
                    ' Ø gewichtet nach ECTS', unsafe_allow_html=True)
        schnitt = daten.notendurchschnitt
        # Skala von 4,0 (links) bis 1,0 (rechts); die Marke zeigt die Zielnote
        anteil = 0.0 if schnitt is None else float((Decimal("4.0") - schnitt) / 3)
        st.markdown(_balken(anteil, float((Decimal("4.0") - ziel.zielnote) / 3)), unsafe_allow_html=True)
        st.markdown(_fakten([("Benötigter Restschnitt", _restschnitt(daten.restschnitt)),
                             ("Beste / schlechteste Note",
                              f"{_zahl(daten.beste_note, 1)} / {_zahl(daten.schlechteste_note, 1)}"),
                             ("Wiederholungen", str(daten.wiederholungen))]), unsafe_allow_html=True)

    @staticmethod
    def _tabelle(student: Student) -> list[dict[str, str | int]]:
        """Module des aktuellen Semesters und die drei zuletzt bewerteten Module davor.

        Aktuell ist das erste Semester, in dem noch nicht alle Module abgeschlossen sind.
        """
        semester = student.studiengang.semester
        if not semester:
            return []
        fertig = (Modulstatus.BESTANDEN, Modulstatus.ENDGUELTIG_NICHT_BESTANDEN)
        aktuell = next((s for s in semester if any(m.status not in fertig for m in s.module)), semester[-1])
        zeilen = [_zeile(aktuell.nummer, m) for m in aktuell.module]
        frueher = [(_letzter_versuch(m)[0] or date.min, s.nummer, m) for s in semester if s is not aktuell
                   for m in s.module if m.pruefungsleistung.versuche
                   and m.pruefungsleistung.versuche[-1].status.ist_bewertet]
        frueher.sort(key=lambda eintrag: eintrag[0], reverse=True)
        return zeilen + [_zeile(nummer, m) for _, nummer, m in frueher[:3]]


class ErfassungView:
    """Formulare zum Anlegen von Modulen, Anmelden von Prüfungen und Erfassen von Ergebnissen."""

    def anzeigen(self, controller: DashboardController) -> None:
        """Zeigt die drei Formulare in eigenen Reitern."""
        student = controller.student
        if student is None:
            st.info("Es sind noch keine Studiendaten vorhanden.")
            return
        modul_tab, anmelde_tab, ergebnis_tab = st.tabs(["Modul anlegen", "Prüfung anmelden", "Ergebnis erfassen"])
        with modul_tab:
            self._modulformular(controller, student)
        with anmelde_tab:
            self._anmeldeformular(controller)
        with ergebnis_tab:
            self._ergebnisformular(controller)

    @staticmethod
    def _ausfuehren(aktion: Callable[[], object], meldung: str) -> None:
        """Führt eine Controller-Aktion aus und zeigt Fehler direkt im Formular an.

        Bei Erfolg wird die Seite neu aufgebaut, damit das Dashboard die neuen Daten zeigt.
        """
        try:
            aktion()
        except (Validierungsfehler, KeyError, sqlite3.Error) as fehler:
            st.error(fehler.args[0] if fehler.args else str(fehler))
            return
        st.session_state[MELDUNG] = meldung
        st.rerun()

    def _modulformular(self, controller: DashboardController, student: Student) -> None:
        semester = student.studiengang.semester
        with st.form("modul_anlegen"):
            links, rechts = st.columns(2)
            nummer = links.number_input("Semester", min_value=1, max_value=30, step=1,
                                        value=semester[-1].nummer if semester else 1)
            ects = rechts.number_input("ECTS", min_value=1, max_value=30, value=5, step=1)
            kuerzel = links.text_input("Kürzel", placeholder="z. B. DLBDSOOFPP01")
            titel = rechts.text_input("Titel", placeholder="z. B. OOP mit Python")
            form = links.selectbox("Prüfungsform", list(Pruefungsform), format_func=lambda f: f.value)
            benotet = rechts.checkbox("benotet", value=True,
                                      help="Unbenotete Leistungen zählen nur für die ECTS, nicht für den Schnitt.")
            if st.form_submit_button("Modul anlegen"):
                self._ausfuehren(
                    lambda: controller.modul_anlegen(int(nummer), kuerzel, titel, int(ects), form, benotet),
                    f"Modul {kuerzel.strip()} angelegt.")

    def _anmeldeformular(self, controller: DashboardController) -> None:
        # Auswahllisten enthalten nur Kürzel (Text), damit Streamlit die Auswahl
        # beim Neuaufbau der Seite sicher wiedererkennt.
        moeglich = {m.kuerzel: m.titel for m in controller.offene_module()
                    if m.status in (Modulstatus.OFFEN, Modulstatus.NICHT_BESTANDEN)}
        if not moeglich:
            st.info("Für kein Modul ist gerade eine Anmeldung möglich.")
            return
        with st.form("pruefung_anmelden"):
            kuerzel = st.selectbox("Modul", list(moeglich), format_func=lambda k: f"{k} – {moeglich[k]}")
            termin = st.date_input("Prüfungstermin (leer lassen, wenn er noch nicht feststeht)", value=None,
                                   format="DD.MM.YYYY")
            if st.form_submit_button("Prüfung anmelden"):
                self._ausfuehren(lambda: controller.versuch_anmelden(kuerzel, termin),
                                 f"Prüfung in {kuerzel} angemeldet.")

    def _ergebnisformular(self, controller: DashboardController) -> None:
        offen = {m.kuerzel: f"{m.kuerzel} – {m.titel}" + ("" if m.pruefungsleistung.benotet else " (unbenotet)")
                 for m in controller.offene_module()
                 if m.status in (Modulstatus.ANGEMELDET, Modulstatus.IN_BEARBEITUNG)}
        if not offen:
            st.info("Es gibt keinen angemeldeten Prüfungsversuch.")
            return
        with st.form("ergebnis_erfassen"):
            kuerzel = st.selectbox("Modul", list(offen), format_func=lambda k: offen[k])
            status = st.selectbox("Status", [Versuchsstatus.IN_BEARBEITUNG, Versuchsstatus.BESTANDEN,
                                             Versuchsstatus.NICHT_BESTANDEN], format_func=lambda s: s.value)
            note = st.selectbox("Note (bei unbenoteten Leistungen leer lassen)", [None, *sorted(NOTENSKALA)],
                                format_func=lambda n: "–" if n is None else _zahl(n, 1))
            if st.form_submit_button("Ergebnis speichern"):
                self._ausfuehren(lambda: controller.ergebnis_erfassen(kuerzel, status, note),
                                 f"Ergebnis für {kuerzel} gespeichert.")
