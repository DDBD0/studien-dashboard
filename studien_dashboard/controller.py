"""Koordiniert die Anwendungsfälle des Dashboards.

Der DashboardController ruft Repository und Service auf und liefert der
Oberfläche vorbereitete Daten. Er kennt nur die abstrakte Klasse
StudienRepository; welche konkrete Speicherung verwendet wird, entscheidet
die Klasse DashboardApp beim Start (Composition Root).
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import TypeVar

from .domain import Modul, Modulstatus, Pruefungsform, Student, Validierungsfehler, Versuchsstatus
from .repository import StudienRepository
from .service import Kennzahlen, KennzahlenService

T = TypeVar("T")


class DashboardController:
    """Anwendungsfälle: Daten laden, Module und Prüfungsergebnisse erfassen."""

    def __init__(self, service: KennzahlenService, repository: StudienRepository) -> None:
        self._service = service
        self._repository = repository
        self._student: Student | None = repository.laden()

    @property
    def student(self) -> Student | None:
        return self._student

    def student_anlegen(self, student: Student) -> None:
        if not isinstance(student, Student):
            raise Validierungsfehler("student muss vom Typ Student sein.")
        self._repository.speichern(student)
        self._student = student

    def _aktueller_student(self) -> Student:
        if self._student is None:
            raise RuntimeError("Es sind noch keine Studiendaten vorhanden.")
        return self._student

    def _aendern(self, aenderung: Callable[[Student], T]) -> T:
        """Führt eine Änderung aus und speichert sie.

        Schlägt die Änderung oder das Speichern fehl, wird der gespeicherte Stand neu
        geladen, damit Objekte im Speicher und Datenbank nicht voneinander abweichen.
        Die Views holen ihre Daten danach neu. Der ursprüngliche Fehler wird
        weitergegeben, auch wenn das erneute Laden scheitert.
        """
        try:
            ergebnis = aenderung(self._aktueller_student())
            self._repository.speichern(self._aktueller_student())
        except Exception:
            with contextlib.suppress(Exception):
                self._student = self._repository.laden()
            raise
        return ergebnis

    # Anwendungsfälle
    def modul_anlegen(self, semester_nr: int, kuerzel: str, titel: str, ects: int,
                      form: Pruefungsform, benotet: bool = True) -> Modul:
        def anlegen(student: Student) -> Modul:
            sg = student.studiengang
            semester = next((s for s in sg.semester if s.nummer == semester_nr and type(semester_nr) is int),
                            None) or sg.semester_hinzufuegen(semester_nr)
            return semester.modul_hinzufuegen(kuerzel, titel, ects, form, benotet)
        return self._aendern(anlegen)

    def versuch_anmelden(self, kuerzel: str, pruefungstermin: date | None) -> None:
        self._aendern(lambda st: st.studiengang.modul_finden(kuerzel)
                      .pruefungsleistung.versuch_hinzufuegen(pruefungstermin))

    def ergebnis_erfassen(self, kuerzel: str, status: Versuchsstatus, note: Decimal | None) -> None:
        def erfassen(student: Student) -> None:
            versuche = student.studiengang.modul_finden(kuerzel).pruefungsleistung.versuche
            if not versuche:
                raise Validierungsfehler("Für dieses Modul gibt es noch keinen Prüfungsversuch.")
            versuche[-1].ergebnis_erfassen(status, note)
        self._aendern(erfassen)

    # Daten für die Views
    def lade_dashboard_daten(self, stichtag: date) -> Kennzahlen:
        return self._service.berechne(self._aktueller_student(), stichtag)

    def offene_module(self) -> list[Modul]:
        """Module, die noch nicht abgeschlossen sind (Auswahl im Erfassungsformular)."""
        return [m for m in self._aktueller_student().studiengang.alle_module()
                if m.status not in (Modulstatus.BESTANDEN, Modulstatus.ENDGUELTIG_NICHT_BESTANDEN)]
