"""Fachklassen des Studien-Dashboards.

Die Klassen setzen das UML-Klassendiagramm um und wissen nichts von Datenbank
oder Oberfläche. Private Attribute beginnen mit einem Unterstrich und werden über
Properties gelesen. Bei einer Komposition legt das Ganze seine Teile selbst an
und gibt sie nur als Tupel heraus.

Typannotationen prüft Python zur Laufzeit nicht. Deshalb kontrollieren die
Konstruktoren und Fabrikmethoden Typ und Wertebereich jeder Eingabe selbst.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from typing import ClassVar, Final, TypeVar

BESTEHENSGRENZE: Final = Decimal("4.0")
NOTENSKALA: Final = frozenset(Decimal(n) for n in
                              ("1.0", "1.3", "1.7", "2.0", "2.3", "2.7", "3.0", "3.3", "3.7", "4.0", "5.0"))


E = TypeVar("E", bound=Enum)


class Validierungsfehler(ValueError):
    """Eine Eingabe verletzt Typ oder Wertebereich einer Fachklasse."""


# Prüfhilfen
def _text(wert: object, feld: str) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise Validierungsfehler(f"{feld} muss ein nicht leerer Text sein.")
    return wert.strip()


def _ganzzahl(wert: object, feld: str, minimum: int = 1, maximum: int | None = None) -> int:
    if type(wert) is not int:                    # schließt auch bool und IntEnum aus
        raise Validierungsfehler(f"{feld} muss eine ganze Zahl sein.")
    if maximum is None and wert < minimum:
        raise Validierungsfehler(f"{feld} muss mindestens {minimum} sein.")
    if maximum is not None and not minimum <= wert <= maximum:
        raise Validierungsfehler(f"{feld} muss zwischen {minimum} und {maximum} liegen.")
    return wert


def _datum(wert: object, feld: str) -> date:
    if not isinstance(wert, date) or isinstance(wert, datetime):
        raise Validierungsfehler(f"{feld} muss ein Datum sein.")
    return wert


def _datum_oder_none(wert: object, feld: str) -> date | None:
    return None if wert is None else _datum(wert, feld)


def _aufzaehlung(wert: object, typ: type[E], feld: str) -> E:
    if not isinstance(wert, typ):
        raise Validierungsfehler(f"{feld} muss vom Typ {typ.__name__} sein.")
    return wert


def _wahrheitswert(wert: object, feld: str) -> bool:
    if not isinstance(wert, bool):
        raise Validierungsfehler(f"{feld} muss True oder False sein.")
    return wert


def _note(wert: object, feld: str = "Note") -> Decimal:
    if not isinstance(wert, Decimal) or not wert.is_finite():
        raise Validierungsfehler(f"{feld} muss eine Zahl vom Typ Decimal sein.")
    if wert not in NOTENSKALA:
        raise Validierungsfehler(f"{feld} {str(wert).replace('.', ',')} gibt es auf der Notenskala nicht "
                                 "(erlaubt: 1,0 bis 4,0 und 5,0).")
    return wert.quantize(Decimal("0.1"))         # 1.30 wird zu 1.3


# Aufzählungstypen
class Abschlussgrad(Enum):
    """Akademischer Grad, mit dem der Studiengang abschließt."""

    BACHELOR_OF_SCIENCE = "B.Sc."
    BACHELOR_OF_ARTS = "B.A."
    BACHELOR_OF_ENGINEERING = "B.Eng."
    MASTER_OF_SCIENCE = "M.Sc."
    MASTER_OF_ARTS = "M.A."


class Pruefungsform(Enum):
    """Form, in der ein Modul geprüft wird."""

    KLAUSUR = "Klausur"
    HAUSARBEIT = "Hausarbeit"
    FALLSTUDIE = "Fallstudie"
    PORTFOLIO = "Portfolio"
    PROJEKTBERICHT = "Projektbericht"
    WORKBOOK = "Workbook"
    FACHPRAESENTATION = "Fachpräsentation"
    MUENDLICHE_PRUEFUNG = "Mündliche Prüfung"


class Versuchsstatus(Enum):
    """Stand eines einzelnen Prüfungsversuchs."""

    ANGEMELDET = "angemeldet"
    IN_BEARBEITUNG = "in Bearbeitung"
    BESTANDEN = "bestanden"
    NICHT_BESTANDEN = "nicht bestanden"

    @property
    def ist_bewertet(self) -> bool:
        return self in (Versuchsstatus.BESTANDEN, Versuchsstatus.NICHT_BESTANDEN)


class Modulstatus(Enum):
    """Stand eines Moduls, abgeleitet aus seinen Prüfungsversuchen."""

    OFFEN = "offen"
    ANGEMELDET = "angemeldet"
    IN_BEARBEITUNG = "in Bearbeitung"
    BESTANDEN = "bestanden"
    NICHT_BESTANDEN = "nicht bestanden"
    ENDGUELTIG_NICHT_BESTANDEN = "endgültig nicht bestanden"


class Zielstatus(Enum):
    """Ergebnis der Bewertung eines Studienziels zum Stichtag."""

    IM_PLAN = "im Plan"
    GEFAEHRDET = "gefährdet"
    VERFEHLT = "verfehlt"


# Prüfungen
class Pruefungsversuch:
    """Ein Versuch einer Prüfungsleistung.

    Angelegt wird er über Pruefungsleistung.versuch_hinzufuegen(). Er kennt seine
    Prüfungsleistung, weil die Notenregeln davon abhängen, ob sie benotet ist.
    """

    def __init__(self, pruefungsleistung: Pruefungsleistung, versuch_nr: int,
                 pruefungstermin: date | None = None) -> None:
        if not isinstance(pruefungsleistung, Pruefungsleistung):
            raise Validierungsfehler("pruefungsleistung muss vom Typ Pruefungsleistung sein.")
        self._pruefungsleistung = pruefungsleistung
        self._versuch_nr = _ganzzahl(versuch_nr, "Versuchsnummer", 1, Pruefungsleistung.MAX_VERSUCHE)
        self._pruefungstermin = _datum_oder_none(pruefungstermin, "Prüfungstermin")
        self._status = Versuchsstatus.ANGEMELDET
        self._note: Decimal | None = None

    @property
    def versuch_nr(self) -> int:
        return self._versuch_nr

    @property
    def pruefungstermin(self) -> date | None:
        return self._pruefungstermin

    @property
    def status(self) -> Versuchsstatus:
        return self._status

    @property
    def note(self) -> Decimal | None:
        return self._note

    def ergebnis_erfassen(self, status: Versuchsstatus, note: Decimal | None = None) -> None:
        """Setzt Status und Note und prüft die fachlichen Regeln.

        - Nur der letzte Versuch darf geändert werden.
        - Unbewertete Versuche (angemeldet, in Bearbeitung) haben keine Note.
        - Bei einer benoteten Prüfungsleistung braucht jeder bewertete Versuch eine Note
          der Notenskala: bestanden 1,0 bis 4,0, nicht bestanden 5,0.
        - Bei einer unbenoteten Prüfungsleistung ist keine Note erlaubt.
        """
        _aufzaehlung(status, Versuchsstatus, "Status")
        if note is not None:
            note = _note(note)
        versuche = self._pruefungsleistung.versuche
        if not versuche or self is not versuche[-1]:
            raise Validierungsfehler("Nur der letzte Prüfungsversuch kann geändert werden.")
        if not status.ist_bewertet:
            if note is not None:
                raise Validierungsfehler("Eine Note ist nur bei einem bewerteten Versuch erlaubt.")
        elif not self._pruefungsleistung.benotet:
            if note is not None:
                raise Validierungsfehler("Diese Prüfungsleistung ist unbenotet; eine Note ist nicht erlaubt.")
        elif note is None:
            raise Validierungsfehler("Diese Prüfungsleistung ist benotet; "
                                     "ein bewerteter Versuch braucht eine Note.")
        elif (status is Versuchsstatus.BESTANDEN) != (note <= BESTEHENSGRENZE):
            raise Validierungsfehler(f"Note {str(note).replace('.', ',')} passt nicht zum Status „{status.value}“.")
        self._status = status
        self._note = note


class Pruefungsleistung:
    """Prüfungsleistung eines Moduls mit höchstens drei Versuchen in fester Reihenfolge.

    Ob sie benotet ist, wird schon beim Anlegen festgelegt. Davon hängen die
    Notenregeln der Versuche und der benötigte Restschnitt ab.
    """

    MAX_VERSUCHE: ClassVar[Final[int]] = 3

    def __init__(self, form: Pruefungsform, benotet: bool = True) -> None:
        self._form = _aufzaehlung(form, Pruefungsform, "Prüfungsform")
        self._benotet = _wahrheitswert(benotet, "benotet")
        self._versuche: list[Pruefungsversuch] = []

    @property
    def form(self) -> Pruefungsform:
        return self._form

    @property
    def benotet(self) -> bool:
        return self._benotet

    @property
    def versuche(self) -> tuple[Pruefungsversuch, ...]:
        return tuple(self._versuche)

    def versuch_hinzufuegen(self, pruefungstermin: date | None = None) -> Pruefungsversuch:
        """Legt den nächsten Versuch an."""
        if len(self._versuche) >= self.MAX_VERSUCHE:
            raise Validierungsfehler(f"Es sind höchstens {self.MAX_VERSUCHE} Versuche erlaubt.")
        if self._versuche and not self._versuche[-1].status.ist_bewertet:
            raise Validierungsfehler("Der vorherige Versuch ist noch nicht bewertet.")
        if any(v.status is Versuchsstatus.BESTANDEN for v in self._versuche):
            raise Validierungsfehler("Die Prüfungsleistung ist bereits bestanden.")
        _datum_oder_none(pruefungstermin, "Prüfungstermin")
        frueher = max((v.pruefungstermin for v in self._versuche if v.pruefungstermin), default=None)
        if pruefungstermin is not None and frueher is not None and pruefungstermin < frueher:
            raise Validierungsfehler("Der Termin liegt vor dem Termin des vorherigen Versuchs.")
        versuch = Pruefungsversuch(self, len(self._versuche) + 1, pruefungstermin)
        self._versuche.append(versuch)
        return versuch

    @property
    def endnote(self) -> Decimal | None:
        """Maßgebliche Note: Note des bestandenen Versuchs (None, falls keiner/unbenotet)."""
        return next((v.note for v in self._versuche if v.status is Versuchsstatus.BESTANDEN), None)


# Studienstruktur
class Modul:
    """Modul mit genau einer Prüfungsleistung (Komposition 1:1)."""

    def __init__(self, kuerzel: str, titel: str, ects: int, form: Pruefungsform,
                 benotet: bool = True) -> None:
        self._kuerzel = _text(kuerzel, "Kürzel")
        self._titel = _text(titel, "Titel")
        self._ects = _ganzzahl(ects, "ECTS")
        self._pruefungsleistung = Pruefungsleistung(form, benotet)

    @property
    def kuerzel(self) -> str:
        return self._kuerzel

    @property
    def titel(self) -> str:
        return self._titel

    @property
    def ects(self) -> int:
        return self._ects

    @property
    def pruefungsleistung(self) -> Pruefungsleistung:
        return self._pruefungsleistung

    @property
    def status(self) -> Modulstatus:
        """Abgeleitetes Attribut /status: ergibt sich aus dem letzten Prüfungsversuch."""
        versuche = self._pruefungsleistung.versuche
        if not versuche:
            return Modulstatus.OFFEN
        letzter = versuche[-1].status
        if letzter is Versuchsstatus.NICHT_BESTANDEN and len(versuche) == Pruefungsleistung.MAX_VERSUCHE:
            return Modulstatus.ENDGUELTIG_NICHT_BESTANDEN
        return Modulstatus[letzter.name]


class Semester:
    """Semester eines Studiengangs.

    Angelegt wird es über Studiengang.semester_hinzufuegen(). Es kennt seinen
    Studiengang; so lässt sich prüfen, ob ein Modulkürzel schon vergeben ist und ob
    die Gesamt-ECTS überschritten würden.
    """

    def __init__(self, studiengang: Studiengang, nummer: int) -> None:
        if not isinstance(studiengang, Studiengang):
            raise Validierungsfehler("studiengang muss vom Typ Studiengang sein.")
        self._studiengang = studiengang
        self._nummer = _ganzzahl(nummer, "Semesternummer", 1, 30)
        self._module: list[Modul] = []

    @property
    def nummer(self) -> int:
        return self._nummer

    @property
    def module(self) -> tuple[Modul, ...]:
        return tuple(self._module)

    def modul_hinzufuegen(self, kuerzel: str, titel: str, ects: int, form: Pruefungsform,
                          benotet: bool = True) -> Modul:
        """Legt ein Modul in diesem Semester an; das Kürzel muss im Studiengang eindeutig sein."""
        modul = Modul(kuerzel, titel, ects, form, benotet)
        sg = self._studiengang
        if any(m.kuerzel == modul.kuerzel for m in sg.alle_module()):
            raise Validierungsfehler(f"Das Modulkürzel {modul.kuerzel} ist bereits vergeben.")
        if sum(m.ects for m in sg.alle_module()) + modul.ects > sg.gesamt_ects:
            raise Validierungsfehler(f"Die Module überschreiten die {sg.gesamt_ects} ECTS des Studiengangs.")
        self._module.append(modul)
        return modul

    def ects_summe(self) -> int:
        return sum(m.ects for m in self._module)


class Studiengang:
    """Studiengang mit Gesamt-ECTS, Regelstudienzeit und seinen Semestern."""

    def __init__(self, bezeichnung: str, abschluss: Abschlussgrad, gesamt_ects: int,
                 regelstudienzeit_monate: int) -> None:
        self._bezeichnung = _text(bezeichnung, "Bezeichnung")
        self._abschluss = _aufzaehlung(abschluss, Abschlussgrad, "Abschluss")
        self._gesamt_ects = _ganzzahl(gesamt_ects, "Gesamt-ECTS", 1, 600)
        self._regelstudienzeit_monate = _ganzzahl(regelstudienzeit_monate, "Regelstudienzeit", 1, 120)
        self._semester: list[Semester] = []

    @property
    def bezeichnung(self) -> str:
        return self._bezeichnung

    @property
    def abschluss(self) -> Abschlussgrad:
        return self._abschluss

    @property
    def gesamt_ects(self) -> int:
        return self._gesamt_ects

    @property
    def regelstudienzeit_monate(self) -> int:
        return self._regelstudienzeit_monate

    @property
    def semester(self) -> tuple[Semester, ...]:
        return tuple(self._semester)

    def semester_hinzufuegen(self, nummer: int) -> Semester:
        semester = Semester(self, nummer)
        if any(s.nummer == semester.nummer for s in self._semester):
            raise Validierungsfehler(f"Semester {nummer} existiert bereits.")
        self._semester.append(semester)
        return semester

    def alle_module(self) -> Iterator[Modul]:
        for semester in self._semester:
            yield from semester.module

    def modul_finden(self, kuerzel: str) -> Modul:
        for modul in self.alle_module():
            if modul.kuerzel == kuerzel:
                return modul
        raise KeyError(f"Modul {kuerzel} nicht gefunden.")

    def erreichte_ects(self) -> int:
        """Alle bestandenen Module, auch unbenotete."""
        return sum(m.ects for m in self.alle_module() if m.status is Modulstatus.BESTANDEN)

    def offene_benotete_ects(self) -> int:
        """ECTS, die noch benotet erworben werden können.

        Von den fehlenden ECTS werden die noch nicht bestandenen Module abgezogen, die als
        unbenotet gekennzeichnet sind, außerdem endgültig nicht bestandene Module, weil
        deren ECTS nicht mehr benotet erworben werden können. Noch nicht erfasste
        Module gelten als benotet.
        """
        abzug = sum(m.ects for m in self.alle_module()
                    if m.status is Modulstatus.ENDGUELTIG_NICHT_BESTANDEN
                    or (m.status is not Modulstatus.BESTANDEN and not m.pruefungsleistung.benotet))
        return max(0, self._gesamt_ects - self.erreichte_ects() - abzug)

    def benotete_module(self) -> list[tuple[Decimal, int]]:
        """(Note, ECTS) aller bestandenen, benoteten Module."""
        return [(note, m.ects) for m in self.alle_module()
                if (note := m.pruefungsleistung.endnote) is not None]

    def notendurchschnitt(self) -> Decimal | None:
        """ECTS-gewichteter Schnitt der benoteten Module; None ohne benotete Module."""
        benotet = self.benotete_module()
        if not benotet:
            return None
        summe = sum((note * ects for note, ects in benotet), Decimal(0))
        return (summe / sum(ects for _, ects in benotet)).quantize(Decimal("0.01"), ROUND_HALF_UP)


# Studierende und Ziele
class Student:
    """Studierende Person; studiert genau einen Studiengang und besitzt ihre Ziele."""

    def __init__(self, name: str, matrikelnummer: str, studienbeginn: date,
                 studiengang: Studiengang) -> None:
        self._name = _text(name, "Name")
        self._matrikelnummer = _text(matrikelnummer, "Matrikelnummer")
        self._studienbeginn = _datum(studienbeginn, "Studienbeginn")
        if not isinstance(studiengang, Studiengang):
            raise Validierungsfehler("studiengang muss vom Typ Studiengang sein.")
        self._studiengang = studiengang          # gerichtete Assoziation "studiert"
        self._ziele: list[Studienziel] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def matrikelnummer(self) -> str:
        return self._matrikelnummer

    @property
    def studienbeginn(self) -> date:
        return self._studienbeginn

    @property
    def studiengang(self) -> Studiengang:
        return self._studiengang

    @property
    def ziele(self) -> tuple[Studienziel, ...]:
        return tuple(self._ziele)

    def zeitziel_hinzufuegen(self, ziel_dauer_monate: int) -> Zeitziel:
        """Legt ein Zeitziel an, das fest zu diesem Studenten gehört."""
        ziel = Zeitziel(ziel_dauer_monate)
        self._ziele.append(ziel)
        return ziel

    def notenziel_hinzufuegen(self, zielnote: Decimal) -> Notenziel:
        """Wie zeitziel_hinzufuegen(), nur für ein Notenziel."""
        ziel = Notenziel(zielnote)
        self._ziele.append(ziel)
        return ziel


def monate_zwischen(von: date, bis: date) -> int:
    """Volle Monate zwischen zwei Daten."""
    return (bis.year - von.year) * 12 + bis.month - von.month - (bis.day < von.day)


def monate_addieren(start: date, monate: int) -> date:
    jahr, monat = divmod(start.month - 1 + monate, 12)
    return date(start.year + jahr, monat + 1, 1)


class Studienziel(ABC):
    """Abstrakte Oberklasse aller Studienziele."""

    def __init__(self, bezeichnung: str) -> None:
        self._bezeichnung = _text(bezeichnung, "Bezeichnung")

    @property
    def bezeichnung(self) -> str:
        return self._bezeichnung

    @abstractmethod
    def bewerte(self, st: Student, stichtag: date) -> Zielstatus:
        """Bewertet das Ziel zum Stichtag."""


class Zeitziel(Studienziel):
    """Ziel 1: Abschluss innerhalb einer Zieldauer (z. B. 36 Monate)."""

    TOLERANZ_MONATE: ClassVar[Final[int]] = 3
    MAX_PROGNOSE_MONATE: ClassVar[Final[int]] = 1200   # weiter als 100 Jahre wird nicht hochgerechnet

    def __init__(self, ziel_dauer_monate: int) -> None:
        self._ziel_dauer_monate = _ganzzahl(ziel_dauer_monate, "Zieldauer", 1, 120)
        super().__init__(f"Abschluss in {ziel_dauer_monate} Monaten")

    @property
    def ziel_dauer_monate(self) -> int:
        return self._ziel_dauer_monate

    def zieltermin(self, st: Student) -> date:
        """Erster Tag des Monats, in dem die Zieldauer endet (z. B. 09/2028)."""
        return monate_addieren(st.studienbeginn, self._ziel_dauer_monate - 1)

    def prognose_abschluss(self, st: Student, stichtag: date) -> date | None:
        """Hochrechnung aus dem bisherigen Tempo.

        None, wenn noch keine ECTS erreicht sind oder der Abschluss mehr als
        100 Jahre entfernt läge.
        """
        ects = st.studiengang.erreichte_ects()
        monate = monate_zwischen(st.studienbeginn, stichtag)
        if ects == 0 or monate <= 0:
            return None
        rest = st.studiengang.gesamt_ects - ects
        if rest <= 0:                                       # fertig: Monat der letzten bestandenen Prüfung
            termine = [v.pruefungstermin for m in st.studiengang.alle_module() for v in m.pruefungsleistung.versuche
                       if v.status is Versuchsstatus.BESTANDEN and v.pruefungstermin is not None]
            return monate_addieren(max(termine, default=stichtag), 0)
        restmonate = rest * monate // ects                 # Monat, in dem das Ziel erreicht wird
        if restmonate > self.MAX_PROGNOSE_MONATE:
            return None
        return monate_addieren(stichtag, restmonate)

    def bewerte(self, st: Student, stichtag: date) -> Zielstatus:
        prognose = self.prognose_abschluss(st, stichtag)
        if prognose is None:
            if monate_zwischen(st.studienbeginn, stichtag) < 1:
                return Zielstatus.IM_PLAN
            return Zielstatus.GEFAEHRDET if st.studiengang.erreichte_ects() == 0 else Zielstatus.VERFEHLT
        verzug = monate_zwischen(self.zieltermin(st), prognose)
        if verzug <= 0:
            return Zielstatus.IM_PLAN
        return Zielstatus.GEFAEHRDET if verzug <= self.TOLERANZ_MONATE else Zielstatus.VERFEHLT


class Notenziel(Studienziel):
    """Ziel 2: ECTS-gewichteter Notenschnitt höchstens zielnote."""

    def __init__(self, zielnote: Decimal) -> None:
        if not isinstance(zielnote, Decimal) or not zielnote.is_finite() \
                or not Decimal("1.0") <= zielnote <= BESTEHENSGRENZE:
            raise Validierungsfehler("Die Zielnote muss ein Decimal zwischen 1,0 und 4,0 sein.")
        self._zielnote = zielnote
        super().__init__(f"Notenschnitt {zielnote} oder besser".replace(".", ","))

    @property
    def zielnote(self) -> Decimal:
        return self._zielnote

    def benoetigter_restschnitt(self, st: Student) -> Decimal | None:
        """Schnitt, der in den noch benotet zu erwerbenden ECTS nötig ist; None, wenn keine offen sind."""
        sg = st.studiengang
        rest = sg.offene_benotete_ects()
        if rest <= 0:
            return None
        benotet = sg.benotete_module()
        summe = sum((note * ects for note, ects in benotet), Decimal(0))
        benotete_ects = sum(ects for _, ects in benotet)
        wert = (self._zielnote * (benotete_ects + rest) - summe) / rest
        return wert.quantize(Decimal("0.01"), ROUND_HALF_UP)

    def bewerte(self, st: Student, stichtag: date) -> Zielstatus:
        schnitt = st.studiengang.notendurchschnitt()
        if schnitt is None or schnitt <= self._zielnote:
            return Zielstatus.IM_PLAN
        rest = self.benoetigter_restschnitt(st)
        return Zielstatus.GEFAEHRDET if rest is not None and rest >= Decimal("1.0") else Zielstatus.VERFEHLT
