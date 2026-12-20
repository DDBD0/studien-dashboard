"""Speichern und Laden der Fachobjekte in SQLite (Repository).

Die Fachklassen kennen die Datenbank nicht; das Repository übersetzt zwischen
Objekten und Tabellen. Kompositionen werden über Fremdschlüssel mit ON DELETE
CASCADE abgebildet. CHECK- und UNIQUE-Regeln sichern die wichtigsten fachlichen
Regeln in der Datenbank ein zweites Mal ab.
"""

from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .domain import (
    NOTENSKALA,
    Abschlussgrad,
    Notenziel,
    Pruefungsform,
    Student,
    Studiengang,
    Validierungsfehler,
    Versuchsstatus,
    Zeitziel,
)

NOTEN_SQL = ", ".join(f"'{n:.1f}'" for n in sorted(NOTENSKALA))

SCHEMA = f"""
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS student (
    id INTEGER PRIMARY KEY CHECK (id = 1),          -- Prototyp: genau eine Person
    name TEXT NOT NULL, matrikelnummer TEXT NOT NULL, studienbeginn TEXT NOT NULL,
    sg_bezeichnung TEXT NOT NULL, sg_abschluss TEXT NOT NULL,
    sg_gesamt_ects INTEGER NOT NULL, sg_regelstudienzeit INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS ziel (
    id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES student(id) ON DELETE CASCADE,
    art TEXT NOT NULL CHECK (art IN ('ZEITZIEL', 'NOTENZIEL')),
    wert TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS semester (
    id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES student(id) ON DELETE CASCADE,
    nummer INTEGER NOT NULL, UNIQUE (student_id, nummer)
);
CREATE TABLE IF NOT EXISTS modul (
    id INTEGER PRIMARY KEY,
    semester_id INTEGER NOT NULL REFERENCES semester(id) ON DELETE CASCADE,
    kuerzel TEXT NOT NULL UNIQUE, titel TEXT NOT NULL,
    ects INTEGER NOT NULL CHECK (ects > 0),
    form TEXT NOT NULL,                             -- Pruefungsleistung (1:1) als Spalten
    benotet INTEGER NOT NULL DEFAULT 1 CHECK (benotet IN (0, 1))
);
CREATE TABLE IF NOT EXISTS pruefungsversuch (
    id INTEGER PRIMARY KEY,
    modul_id INTEGER NOT NULL REFERENCES modul(id) ON DELETE CASCADE,
    versuch_nr INTEGER NOT NULL CHECK (versuch_nr BETWEEN 1 AND 3),
    pruefungstermin TEXT,
    status TEXT NOT NULL CHECK (status IN ('ANGEMELDET', 'IN_BEARBEITUNG', 'BESTANDEN', 'NICHT_BESTANDEN')),
    note TEXT CHECK (note IS NULL OR note IN ({NOTEN_SQL})),
    CHECK (note IS NULL OR status IN ('BESTANDEN', 'NICHT_BESTANDEN')),
    UNIQUE (modul_id, versuch_nr)
);
"""


class StudienRepository(ABC):
    """Schnittstelle der Persistenz. Der Controller kennt nur diese abstrakte Klasse."""

    @abstractmethod
    def laden(self) -> Student | None:
        """Lädt den gespeicherten Studenten oder None, falls noch keine Daten vorliegen."""

    @abstractmethod
    def speichern(self, student: Student) -> None:
        """Speichert den vollständigen Zustand des Studenten."""


class SqliteStudienRepository(StudienRepository):
    """Speichert die Fachobjekte in einer lokalen SQLite-Datei, ohne Datenbankserver."""

    def __init__(self, pfad: Path | str) -> None:
        self._pfad = Path(pfad)
        con = self._verbinden()
        try:
            con.executescript(SCHEMA)
            spalten = {zeile[1] for zeile in con.execute("PRAGMA table_info(modul)")}
            if "benotet" not in spalten:              # Datenbank aus einer früheren Version
                # Spalte und Daten in einer Transaktion ergänzen, damit nichts halb fertig bleibt.
                # Bisher stand "bewertet ohne Note" für eine unbenotete Leistung.
                con.executescript("""
                    BEGIN;
                    ALTER TABLE modul ADD COLUMN benotet INTEGER NOT NULL DEFAULT 1 CHECK (benotet IN (0, 1));
                    UPDATE modul SET benotet = 0 WHERE id IN (SELECT modul_id FROM pruefungsversuch
                        WHERE status IN ('BESTANDEN', 'NICHT_BESTANDEN') AND note IS NULL);
                    COMMIT;
                """)
        finally:
            con.close()

    def _verbinden(self) -> sqlite3.Connection:
        con = sqlite3.connect(self._pfad)
        con.execute("PRAGMA foreign_keys = ON")
        return con

    def speichern(self, student: Student) -> None:
        """Schreibt den Gesamtzustand in einer Transaktion (alles oder nichts)."""
        sg = student.studiengang
        con = self._verbinden()
        try:
            with con:
                con.execute("DELETE FROM student")   # CASCADE entfernt alle Teile
                con.execute("INSERT INTO student VALUES (1, ?, ?, ?, ?, ?, ?, ?)",
                            (student.name, student.matrikelnummer, student.studienbeginn.isoformat(),
                             sg.bezeichnung, sg.abschluss.name, sg.gesamt_ects, sg.regelstudienzeit_monate))
                for ziel in student.ziele:
                    if isinstance(ziel, Zeitziel):
                        con.execute("INSERT INTO ziel (student_id, art, wert) VALUES (1, 'ZEITZIEL', ?)",
                                    (str(ziel.ziel_dauer_monate),))
                    elif isinstance(ziel, Notenziel):
                        con.execute("INSERT INTO ziel (student_id, art, wert) VALUES (1, 'NOTENZIEL', ?)",
                                    (str(ziel.zielnote),))
                for semester in sg.semester:
                    sem_id = con.execute("INSERT INTO semester (student_id, nummer) VALUES (1, ?)",
                                         (semester.nummer,)).lastrowid
                    for modul in semester.module:
                        mod_id = con.execute(
                            "INSERT INTO modul (semester_id, kuerzel, titel, ects, form, benotet) "
                            "VALUES (?, ?, ?, ?, ?, ?)",
                            (sem_id, modul.kuerzel, modul.titel, modul.ects,
                             modul.pruefungsleistung.form.name, int(modul.pruefungsleistung.benotet))).lastrowid
                        for v in modul.pruefungsleistung.versuche:
                            con.execute(
                                "INSERT INTO pruefungsversuch "
                                "(modul_id, versuch_nr, pruefungstermin, status, note) VALUES (?, ?, ?, ?, ?)",
                                (mod_id, v.versuch_nr,
                                 v.pruefungstermin.isoformat() if v.pruefungstermin else None,
                                 v.status.name, f"{v.note:.1f}" if v.note is not None else None))
        finally:
            con.close()

    def laden(self) -> Student | None:
        """Baut die Objekte über die Fabrikmethoden der Fachklassen neu auf.

        Gespeicherte Werte werden dadurch genauso geprüft wie neue Eingaben.
        Ungültige oder von außen veränderte Daten lösen einen Validierungsfehler aus.
        """
        con = self._verbinden()
        try:
            return self._aufbauen(con)
        except (KeyError, TypeError, ValueError, InvalidOperation) as fehler:
            if isinstance(fehler, Validierungsfehler):
                raise
            raise Validierungsfehler(f"Gespeicherte Daten sind ungültig: {fehler}") from fehler
        finally:
            con.close()

    @staticmethod
    def _aufbauen(con: sqlite3.Connection) -> Student | None:
        zeile = con.execute("SELECT name, matrikelnummer, studienbeginn, sg_bezeichnung, sg_abschluss, "
                            "sg_gesamt_ects, sg_regelstudienzeit FROM student").fetchone()
        if zeile is None:
            return None
        name, matrikel, beginn, sg_bez, sg_abs, sg_ects, sg_rsz = zeile
        sg = Studiengang(sg_bez, Abschlussgrad[sg_abs], sg_ects, sg_rsz)
        student = Student(name, matrikel, date.fromisoformat(beginn), sg)
        for art, wert in con.execute("SELECT art, wert FROM ziel ORDER BY id"):
            if art == "ZEITZIEL":
                student.zeitziel_hinzufuegen(int(wert))
            elif art == "NOTENZIEL":
                student.notenziel_hinzufuegen(Decimal(wert))
            else:
                raise Validierungsfehler(f"Unbekannte Zielart {art!r}.")
        for sem_id, nummer in con.execute("SELECT id, nummer FROM semester ORDER BY id").fetchall():
            semester = sg.semester_hinzufuegen(nummer)
            for mod_id, kuerzel, titel, ects, form, benotet in con.execute(
                    "SELECT id, kuerzel, titel, ects, form, benotet FROM modul WHERE semester_id = ? ORDER BY id",
                    (sem_id,)).fetchall():
                modul = semester.modul_hinzufuegen(kuerzel, titel, ects, Pruefungsform[form],
                                                   {0: False, 1: True}[benotet])
                for nr, termin, status, note in con.execute(
                        "SELECT versuch_nr, pruefungstermin, status, note FROM pruefungsversuch "
                        "WHERE modul_id = ? ORDER BY versuch_nr", (mod_id,)).fetchall():
                    versuch = modul.pruefungsleistung.versuch_hinzufuegen(
                        date.fromisoformat(termin) if termin is not None else None)
                    if nr != versuch.versuch_nr:
                        raise Validierungsfehler(f"Modul {kuerzel}: Versuch {nr} folgt nicht lückenlos.")
                    versuch.ergebnis_erfassen(Versuchsstatus[status], Decimal(note) if note is not None else None)
        return student
