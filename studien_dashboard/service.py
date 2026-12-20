"""Berechnungen, die mehrere Fachobjekte betreffen.

Der KennzahlenService berechnet aus einem Studenten die Kennzahlen des
Dashboards. Er speichert keinen Zustand und kennt weder Oberfläche noch
Datenbank. Das Ergebnis ist ein unveränderliches Datentransferobjekt (DTO).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from .domain import Notenziel, Student, Validierungsfehler, Zeitziel, Zielstatus, monate_zwischen


@dataclass(frozen=True)
class Kennzahlen:
    """Ergebnis der Auswertung zu einem Stichtag; als eingefrorene Datenklasse nur lesbar."""

    stichtag: date
    erreichte_ects: int
    gesamt_ects: int
    soll_ects: int
    tempo: Decimal | None
    prognose: date | None
    zieltermin: date | None
    notendurchschnitt: Decimal | None
    restschnitt: Decimal | None
    beste_note: Decimal | None
    schlechteste_note: Decimal | None
    wiederholungen: int
    zielstatus: dict[str, Zielstatus]


class KennzahlenService:
    """Berechnet die Kennzahlen des Dashboards aus den Fachobjekten."""

    def berechne(self, student: Student, stichtag: date) -> Kennzahlen:
        """Wertet alle Ziele und Kennzahlen des Studenten zum Stichtag aus."""
        if not isinstance(stichtag, date) or isinstance(stichtag, datetime):
            raise Validierungsfehler("Der Stichtag muss ein Datum sein.")
        sg = student.studiengang
        monate = monate_zwischen(student.studienbeginn, stichtag)
        ects = sg.erreichte_ects()
        soll = min(sg.gesamt_ects, max(0, round(sg.gesamt_ects * monate / sg.regelstudienzeit_monate)))
        noten = [note for note, _ in sg.benotete_module()]
        zeitziel = next((z for z in student.ziele if isinstance(z, Zeitziel)), None)
        notenziel = next((z for z in student.ziele if isinstance(z, Notenziel)), None)
        return Kennzahlen(
            stichtag=stichtag,
            erreichte_ects=ects,
            gesamt_ects=sg.gesamt_ects,
            soll_ects=soll,
            tempo=(Decimal(ects) / monate).quantize(Decimal("0.1"), ROUND_HALF_UP) if monate > 0 else None,
            prognose=zeitziel.prognose_abschluss(student, stichtag) if zeitziel else None,
            zieltermin=zeitziel.zieltermin(student) if zeitziel else None,
            notendurchschnitt=sg.notendurchschnitt(),
            restschnitt=notenziel.benoetigter_restschnitt(student) if notenziel else None,
            beste_note=min(noten) if noten else None,
            schlechteste_note=max(noten) if noten else None,
            wiederholungen=sum(max(0, len(m.pruefungsleistung.versuche) - 1) for m in sg.alle_module()),
            zielstatus={z.bezeichnung: z.bewerte(student, stichtag) for z in student.ziele},
        )
