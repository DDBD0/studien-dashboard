"""Automatisierte Tests der Fachklassen, der Persistenz und der Kennzahlen (pytest)."""

import sqlite3
from datetime import date
from decimal import Decimal
from enum import IntEnum

import pytest

from studien_dashboard.beispieldaten import Beispieldaten
from studien_dashboard.controller import DashboardController
from studien_dashboard.domain import (
    Abschlussgrad,
    Modul,
    Modulstatus,
    Notenziel,
    Pruefungsform,
    Pruefungsleistung,
    Student,
    Studiengang,
    Validierungsfehler,
    Versuchsstatus,
    Zielstatus,
)
from studien_dashboard.repository import SqliteStudienRepository
from studien_dashboard.service import KennzahlenService

STICHTAG = date(2026, 10, 1)


class Groesse(IntEnum):
    FUENF = 5


def test_kennzahlen_entsprechen_der_skizze(tmp_path):
    controller = DashboardController(KennzahlenService(), SqliteStudienRepository(tmp_path / "t.db"))
    controller.student_anlegen(Beispieldaten.erstellen())
    k = controller.lade_dashboard_daten(STICHTAG)
    assert (k.erreichte_ects, k.soll_ects) == (65, 60)
    assert k.notendurchschnitt == Decimal("1.90")
    assert k.restschnitt == Decimal("2.06")
    assert k.tempo == Decimal("5.4")
    assert k.prognose == date(2028, 7, 1) and k.zieltermin == date(2028, 9, 1)
    assert (k.beste_note, k.schlechteste_note, k.wiederholungen) == (Decimal("1.3"), Decimal("2.7"), 1)
    assert set(k.zielstatus.values()) == {Zielstatus.IM_PLAN}


def test_speichern_und_laden_ergibt_gleiche_kennzahlen(tmp_path):
    pfad = tmp_path / "t.db"
    controller = DashboardController(KennzahlenService(), SqliteStudienRepository(pfad))
    controller.student_anlegen(Beispieldaten.erstellen())
    neu = DashboardController(KennzahlenService(), SqliteStudienRepository(pfad))   # simuliert Programmneustart
    assert neu.lade_dashboard_daten(STICHTAG) == controller.lade_dashboard_daten(STICHTAG)


def test_modulstatus_wird_abgeleitet():
    sg = Beispieldaten.erstellen().studiengang
    assert sg.modul_finden("OOP").status is Modulstatus.IN_BEARBEITUNG
    assert sg.modul_finden("KR2").status is Modulstatus.ANGEMELDET
    assert sg.modul_finden("NWS").status is Modulstatus.OFFEN
    assert sg.modul_finden("MA2").status is Modulstatus.BESTANDEN


def test_unbenotet_bestanden_zaehlt_ects_aber_nicht_fuer_schnitt():
    st = Beispieldaten.erstellen()
    modul = st.studiengang.semester[2].modul_hinzufuegen("PRJ", "Projekt", 5, Pruefungsform.PROJEKTBERICHT,
                                                         benotet=False)
    modul.pruefungsleistung.versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.BESTANDEN)
    assert st.studiengang.erreichte_ects() == 70
    assert st.studiengang.notendurchschnitt() == Decimal("1.90")


def test_regeln_der_pruefungsversuche():
    pl = Pruefungsleistung(Pruefungsform.KLAUSUR)
    with pytest.raises(Validierungsfehler):
        pl.versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.ANGEMELDET, Decimal("1.0"))
    with pytest.raises(Validierungsfehler):
        pl.versuch_hinzufuegen()                               # vorheriger noch unbewertet
    pl.versuche[0].ergebnis_erfassen(Versuchsstatus.NICHT_BESTANDEN, Decimal("5.0"))
    pl.versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.NICHT_BESTANDEN, Decimal("5.0"))
    pl.versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.NICHT_BESTANDEN, Decimal("5.0"))
    with pytest.raises(Validierungsfehler):
        pl.versuch_hinzufuegen()                               # höchstens drei Versuche


def test_optionale_rueckgabewerte():
    st = Beispieldaten.erstellen()
    zeitziel, notenziel = st.ziele
    assert zeitziel.prognose_abschluss(st, st.studienbeginn) is None   # noch keine Zeit vergangen
    leer = type(st)("X", "1", date(2026, 1, 1), type(st.studiengang)("Y", st.studiengang.abschluss, 5, 6))
    leer.studiengang.semester_hinzufuegen(1).modul_hinzufuegen("A", "A", 5, Pruefungsform.KLAUSUR) \
        .pruefungsleistung.versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.BESTANDEN, Decimal("1.0"))
    assert notenziel.benoetigter_restschnitt(leer) is None             # nichts mehr offen


def test_restschnitt_beruecksichtigt_unbenotete_offene_module():
    st = Beispieldaten.erstellen()
    sg, notenziel = st.studiengang, st.ziele[1]
    assert sg.offene_benotete_ects() == 115
    sg.semester_hinzufuegen(4).modul_hinzufuegen("PRA", "Praxisphase", 30, Pruefungsform.PROJEKTBERICHT,
                                                  benotet=False)
    assert sg.offene_benotete_ects() == 85                           # 180 - 65 - 30
    assert notenziel.benoetigter_restschnitt(st) == Decimal("2.08")  # statt 2,06


@pytest.mark.parametrize("aufruf", [
    lambda: Modul("X", "Titel", "5", Pruefungsform.KLAUSUR),            # ECTS als Text
    lambda: Modul("X", "Titel", 0, Pruefungsform.KLAUSUR),              # ECTS nicht positiv
    lambda: Modul("X", "Titel", True, Pruefungsform.KLAUSUR),           # bool ist keine ECTS-Zahl
    lambda: Modul("X", " ", 5, Pruefungsform.KLAUSUR),                  # leerer Titel
    lambda: Modul("X", "Titel", 5, "KLAUSUR"),                          # Prüfungsform als Text
    lambda: Modul("X", "Titel", 5, Pruefungsform.KLAUSUR, benotet="ja"),
    lambda: Student("A", "1", "2025-10-01", Beispieldaten.erstellen().studiengang),
    lambda: Studiengang("Y", "B.Sc.", 180, 36),
    lambda: Notenziel(Decimal("0.5")),
    lambda: Notenziel(2.0),
])
def test_validierung_der_eingaben(aufruf):
    with pytest.raises(Validierungsfehler):
        aufruf()


@pytest.mark.parametrize("benotet, status, note", [
    (True, Versuchsstatus.BESTANDEN, Decimal("2.2")),     # nicht auf der Notenskala
    (True, Versuchsstatus.BESTANDEN, 1.7),                # float statt Decimal
    (True, "BESTANDEN", Decimal("1.7")),                  # Status als Text
    (True, Versuchsstatus.BESTANDEN, None),               # benotet, aber ohne Note
    (True, Versuchsstatus.NICHT_BESTANDEN, Decimal("4.0")),
    (False, Versuchsstatus.BESTANDEN, Decimal("1.7")),    # unbenotet, aber mit Note
])
def test_validierung_der_ergebniserfassung(benotet, status, note):
    versuch = Pruefungsleistung(Pruefungsform.KLAUSUR, benotet).versuch_hinzufuegen(date(2026, 3, 1))
    with pytest.raises(Validierungsfehler):
        versuch.ergebnis_erfassen(status, note)
    assert versuch.status is Versuchsstatus.ANGEMELDET and versuch.note is None   # unverändert


def test_regeln_im_studiengang():
    sg = Beispieldaten.erstellen().studiengang
    with pytest.raises(Validierungsfehler):
        sg.semester[2].modul_hinzufuegen("OOP", "Doppelt", 5, Pruefungsform.KLAUSUR)    # Kürzel vergeben
    with pytest.raises(Validierungsfehler):
        sg.semester[2].modul_hinzufuegen("BIG", "Zu groß", 101, Pruefungsform.KLAUSUR)  # über 180 ECTS
    erster = sg.modul_finden("MA2").pruefungsleistung.versuche[0]
    with pytest.raises(Validierungsfehler):
        erster.ergebnis_erfassen(Versuchsstatus.BESTANDEN, Decimal("1.0"))             # nur letzter Versuch
    pl = sg.modul_finden("KR2").pruefungsleistung
    pl.versuche[-1].ergebnis_erfassen(Versuchsstatus.NICHT_BESTANDEN, Decimal("5.0"))
    with pytest.raises(Validierungsfehler):
        pl.versuch_hinzufuegen(date(2026, 1, 1))                                       # Termin vor Versuch 1


@pytest.mark.parametrize("manipulation", [
    "UPDATE modul SET ects = 'fünf' WHERE kuerzel = 'ITS'",
    "UPDATE modul SET titel = '' WHERE kuerzel = 'ITS'",
    "UPDATE modul SET benotet = 0 WHERE kuerzel = 'ITS'",            # Note bei unbenoteter Leistung
    "UPDATE ziel SET wert = '0.5' WHERE art = 'NOTENZIEL'",
    "UPDATE student SET studienbeginn = 'gestern'",
    "UPDATE pruefungsversuch SET versuch_nr = 3 WHERE modul_id = (SELECT id FROM modul WHERE kuerzel = 'KR2')",
])
def test_manipulierte_daten_werden_beim_laden_abgelehnt(tmp_path, manipulation):
    pfad = tmp_path / "t.db"
    SqliteStudienRepository(pfad).speichern(Beispieldaten.erstellen())
    con = sqlite3.connect(pfad)
    with con:
        con.execute(manipulation)
    con.close()
    with pytest.raises(Validierungsfehler):
        SqliteStudienRepository(pfad).laden()


def test_endgueltig_nicht_bestanden_zaehlt_nicht_mehr_als_offen():
    st = Student("A", "1", date(2025, 10, 1), Studiengang("Y", Abschlussgrad.BACHELOR_OF_SCIENCE, 10, 6))
    notenziel = st.notenziel_hinzufuegen(Decimal("2.0"))
    semester = st.studiengang.semester_hinzufuegen(1)
    semester.modul_hinzufuegen("A", "A", 5, Pruefungsform.KLAUSUR).pruefungsleistung \
        .versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.BESTANDEN, Decimal("3.0"))
    pl = semester.modul_hinzufuegen("B", "B", 5, Pruefungsform.KLAUSUR).pruefungsleistung
    for _ in range(3):
        pl.versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.NICHT_BESTANDEN, Decimal("5.0"))
    assert st.studiengang.offene_benotete_ects() == 0
    assert notenziel.benoetigter_restschnitt(st) is None
    assert notenziel.bewerte(st, date(2026, 4, 1)) is Zielstatus.VERFEHLT


def _struktur(st):
    return [(s.nummer, m.kuerzel, m.ects, m.pruefungsleistung.form, m.pruefungsleistung.benotet,
             [(v.versuch_nr, v.pruefungstermin, v.status, v.note) for v in m.pruefungsleistung.versuche])
            for s in st.studiengang.semester for m in s.module]


def test_unbenotete_module_ueberstehen_speichern_und_laden(tmp_path):
    st = Beispieldaten.erstellen()
    sem4 = st.studiengang.semester_hinzufuegen(4)
    sem4.modul_hinzufuegen("PRJ", "Projekt", 5, Pruefungsform.PROJEKTBERICHT, benotet=False) \
        .pruefungsleistung.versuch_hinzufuegen(date(2026, 9, 1)).ergebnis_erfassen(Versuchsstatus.BESTANDEN)
    sem4.modul_hinzufuegen("SEM", "Seminar", 5, Pruefungsform.FACHPRAESENTATION, benotet=False)
    repo = SqliteStudienRepository(tmp_path / "t.db")
    repo.speichern(st)
    assert _struktur(repo.laden()) == _struktur(st)


def test_datenbank_der_vorversion_wird_ergaenzt(tmp_path):
    pfad = tmp_path / "alt.db"
    st = Beispieldaten.erstellen()
    st.studiengang.semester_hinzufuegen(4).modul_hinzufuegen(
        "PRJ", "Projekt", 5, Pruefungsform.PROJEKTBERICHT, benotet=False) \
        .pruefungsleistung.versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.BESTANDEN)
    SqliteStudienRepository(pfad).speichern(st)
    con = sqlite3.connect(pfad)
    with con:
        con.execute("ALTER TABLE modul DROP COLUMN benotet")          # Zustand der Vorversion
    con.close()
    geladen = SqliteStudienRepository(pfad).laden()
    assert geladen.studiengang.modul_finden("PRJ").pruefungsleistung.benotet is False
    assert geladen.studiengang.modul_finden("ITS").pruefungsleistung.benotet is True


def test_controller_verwirft_fehlgeschlagene_aenderung(tmp_path):
    controller = DashboardController(KennzahlenService(), SqliteStudienRepository(tmp_path / "t.db"))
    controller.student_anlegen(Beispieldaten.erstellen())
    with pytest.raises(Validierungsfehler):
        controller.modul_anlegen(4, "NEU", "Neu", 0, Pruefungsform.KLAUSUR)     # 0 ECTS
    assert [s.nummer for s in controller.student.studiengang.semester] == [1, 2, 3]


def test_stichtag_vor_studienbeginn_liefert_neutrale_werte():
    leer = Student("A", "1", date(2026, 10, 1), Studiengang("Y", Abschlussgrad.BACHELOR_OF_SCIENCE, 180, 36))
    leer.zeitziel_hinzufuegen(36)
    k = KennzahlenService().berechne(leer, date(2026, 9, 1))
    assert (k.soll_ects, k.tempo, k.prognose) == (0, None, None)
    assert k.zielstatus == {"Abschluss in 36 Monaten": Zielstatus.IM_PLAN}
    with pytest.raises(Validierungsfehler):
        KennzahlenService().berechne(leer, "2026-09-01")


def test_sehr_langsames_tempo_fuehrt_nicht_zum_absturz():
    st = Student("A", "1", date(2025, 1, 1), Studiengang("Y", Abschlussgrad.BACHELOR_OF_SCIENCE, 600, 120))
    zeitziel = st.zeitziel_hinzufuegen(120)
    st.studiengang.semester_hinzufuegen(1).modul_hinzufuegen("A", "A", 1, Pruefungsform.KLAUSUR) \
        .pruefungsleistung.versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.BESTANDEN, Decimal("2.0"))
    k = KennzahlenService().berechne(st, date(2045, 1, 1))
    assert k.prognose is None and zeitziel.bewerte(st, date(2045, 1, 1)) is Zielstatus.VERFEHLT


@pytest.mark.parametrize("aufruf", [
    lambda: Studiengang("Y", Abschlussgrad.BACHELOR_OF_SCIENCE, 601, 36),       # über 600 ECTS
    lambda: Studiengang("Y", Abschlussgrad.BACHELOR_OF_SCIENCE, 180, 121),      # über 120 Monate
    lambda: Beispieldaten.erstellen().zeitziel_hinzufuegen(121),
    lambda: Beispieldaten.erstellen().studiengang.semester_hinzufuegen(31),
    lambda: Modul("X", "Titel", Groesse.FUENF, Pruefungsform.KLAUSUR),           # IntEnum statt int
])
def test_obergrenzen_und_int_unterklassen(aufruf):
    with pytest.raises(Validierungsfehler):
        aufruf()


def test_note_wird_auf_eine_nachkommastelle_gebracht():
    versuch = Pruefungsleistung(Pruefungsform.KLAUSUR).versuch_hinzufuegen()
    versuch.ergebnis_erfassen(Versuchsstatus.BESTANDEN, Decimal("1.30"))
    assert str(versuch.note) == "1.3"


def test_versuch_ohne_termin_umgeht_die_reihenfolge_nicht():
    pl = Pruefungsleistung(Pruefungsform.KLAUSUR)
    pl.versuch_hinzufuegen(date(2026, 5, 1)).ergebnis_erfassen(Versuchsstatus.NICHT_BESTANDEN, Decimal("5.0"))
    pl.versuch_hinzufuegen().ergebnis_erfassen(Versuchsstatus.NICHT_BESTANDEN, Decimal("5.0"))
    with pytest.raises(Validierungsfehler):
        pl.versuch_hinzufuegen(date(2026, 1, 1))


def test_semesterreihenfolge_bleibt_beim_laden_erhalten(tmp_path):
    st = Student("A", "1", date(2025, 10, 1), Studiengang("Y", Abschlussgrad.BACHELOR_OF_SCIENCE, 180, 36))
    st.studiengang.semester_hinzufuegen(3)
    st.studiengang.semester_hinzufuegen(1)
    repo = SqliteStudienRepository(tmp_path / "t.db")
    repo.speichern(st)
    assert [s.nummer for s in repo.laden().studiengang.semester] == [3, 1]


class _DefektesRepository(SqliteStudienRepository):
    """Simuliert eine volle Festplatte: Speichern schlägt immer fehl."""

    def speichern(self, student):
        raise OSError("Datenträger voll")


def test_controller_laedt_nach_speicherfehler_neu(tmp_path):
    pfad = tmp_path / "t.db"
    SqliteStudienRepository(pfad).speichern(Beispieldaten.erstellen())
    controller = DashboardController(KennzahlenService(), _DefektesRepository(pfad))
    with pytest.raises(OSError):
        controller.modul_anlegen(3, "NEU", "Neu", 5, Pruefungsform.KLAUSUR)
    with pytest.raises(KeyError):
        controller.student.studiengang.modul_finden("NEU")              # nicht im Speicher geblieben


def test_zeitziel_bleibt_nach_dem_abschluss_im_plan():
    st = Student("A", "1", date(2025, 10, 1), Studiengang("Y", Abschlussgrad.BACHELOR_OF_SCIENCE, 10, 36))
    zeitziel = st.zeitziel_hinzufuegen(36)
    st.studiengang.semester_hinzufuegen(1).modul_hinzufuegen("A", "A", 10, Pruefungsform.KLAUSUR) \
        .pruefungsleistung.versuch_hinzufuegen(date(2026, 6, 1)) \
        .ergebnis_erfassen(Versuchsstatus.BESTANDEN, Decimal("2.0"))
    for stichtag in (date(2026, 7, 1), date(2029, 1, 1), date(2035, 1, 1)):
        assert zeitziel.prognose_abschluss(st, stichtag) == date(2026, 6, 1)
        assert zeitziel.bewerte(st, stichtag) is Zielstatus.IM_PLAN


def test_pruefungstermin_vor_studienbeginn_wird_abgelehnt(tmp_path):
    controller = DashboardController(KennzahlenService(), SqliteStudienRepository(tmp_path / "t.db"))
    controller.student_anlegen(Beispieldaten.erstellen())
    with pytest.raises(Validierungsfehler):
        controller.versuch_anmelden("NWS", date(2020, 1, 1))
