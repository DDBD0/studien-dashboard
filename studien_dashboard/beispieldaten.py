"""Beispieldaten für die erste Ausführung (entsprechen der Dashboard-Skizze aus Phase 1)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Final

from .domain import Abschlussgrad, Student, Studiengang
from .domain import Pruefungsform as F
from .domain import Versuchsstatus as V


class Beispieldaten:
    """Erzeugt einen Studenten mit 13 bestandenen Modulen (65 ECTS, Schnitt 1,90)."""

    BESTANDEN: Final = (  # (Semester, Kürzel, Titel, Form, Versuche als (Termin, Note))
        (1, "ITS", "Einführung in die IT-Sicherheit", F.KLAUSUR, [(date(2025, 12, 10), "1.7")]),
        (1, "MA1", "Mathematik I", F.KLAUSUR, [(date(2026, 1, 15), "2.3")]),
        (1, "PRG", "Grundlagen der Programmierung", F.PORTFOLIO, [(date(2026, 1, 30), "1.3")]),
        (1, "BS", "Betriebssysteme", F.KLAUSUR, [(date(2026, 2, 20), "2.0")]),
        (1, "BWL", "Grundlagen der BWL", F.FALLSTUDIE, [(date(2026, 3, 10), "1.7")]),
        (2, "MA2", "Mathematik II", F.KLAUSUR, [(date(2026, 2, 24), "5.0"), (date(2026, 4, 14), "2.7")]),
        (2, "DB", "Datenbanken", F.KLAUSUR, [(date(2026, 5, 20), "1.7")]),
        (2, "NET", "Rechnernetze", F.KLAUSUR, [(date(2026, 6, 10), "2.0")]),
        (2, "KR1", "Kryptografie I", F.KLAUSUR, [(date(2026, 6, 25), "1.7")]),
        (2, "ALG", "Algorithmen und Datenstrukturen", F.KLAUSUR, [(date(2026, 7, 15), "2.0")]),
        (2, "SWE", "Software Engineering", F.HAUSARBEIT, [(date(2026, 8, 5), "1.3")]),
        (2, "REC", "IT-Recht", F.KLAUSUR, [(date(2026, 8, 25), "2.3")]),
        (2, "WIS", "Wissenschaftliches Arbeiten", F.HAUSARBEIT, [(date(2026, 9, 15), "2.0")]),
    )

    @classmethod
    def erstellen(cls) -> Student:
        """Erzeugt den Studenten mit den Daten der Skizze (Stand 01.10.2026)."""
        sg = Studiengang("Cyber Security", Abschlussgrad.BACHELOR_OF_SCIENCE, 180, 36)
        student = Student("Denis Depner", "92208515", date(2025, 10, 1), sg)
        student.zeitziel_hinzufuegen(36)
        student.notenziel_hinzufuegen(Decimal("2.0"))
        semester = {n: sg.semester_hinzufuegen(n) for n in (1, 2, 3)}
        for sem, kuerzel, titel, form, versuche in cls.BESTANDEN:
            modul = semester[sem].modul_hinzufuegen(kuerzel, titel, 5, form)
            for termin, note in versuche:
                versuch = modul.pruefungsleistung.versuch_hinzufuegen(termin)
                d = Decimal(note)
                versuch.ergebnis_erfassen(V.BESTANDEN if d <= Decimal("4.0") else V.NICHT_BESTANDEN, d)
        oop = semester[3].modul_hinzufuegen("OOP", "OOP mit Python", 5, F.PORTFOLIO)
        oop.pruefungsleistung.versuch_hinzufuegen(date(2026, 11, 30)).ergebnis_erfassen(V.IN_BEARBEITUNG)
        semester[3].modul_hinzufuegen("KR2", "Kryptografie II", 5, F.KLAUSUR) \
            .pruefungsleistung.versuch_hinzufuegen(date(2026, 11, 12))
        semester[3].modul_hinzufuegen("NWS", "Netzwerksicherheit", 5, F.FALLSTUDIE)
        return student
