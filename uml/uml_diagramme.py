"""Zeichnet die beiden UML-Klassendiagramme, Stand nach dem Feedback zu Phase 2.

architektur.svg: Gesamtarchitektur, Fachklassen nur mit Namen
fachklassen.svg: Fachklassen aus domain.py mit allen Attributen und Operationen
"""
from pathlib import Path

from umlsvg import Klasse as K
from umlsvg import Notiz, Paket, dokument, kante, tw

OUT = Path(__file__).parent
E = "enumeration"

# Gesamtarchitektur
app = K("DashboardApp", [], ["+ starten()"])
dview = K("DashboardView", [], ["+ anzeigen(daten: Kennzahlen, student: Student)"])
eview = K("ErfassungView", [], ["+ anzeigen(controller: DashboardController)"])
fabrik = K("DiagrammFabrik", [], ["_+ fortschritt(daten: Kennzahlen, student: Student): Figure",
                                  "_+ noten(student: Student, zielnote: Decimal [0..1]): Figure"])
ctrl = K("DashboardController", [], ["+ student_anlegen(student: Student)",
                                     "+ modul_anlegen(semester_nr: int, kuerzel: str, titel: str,",
                                     "      ects: int, form: Pruefungsform, benotet: bool): Modul",
                                     "+ versuch_anmelden(kuerzel: str, pruefungstermin: date [0..1])",
                                     "+ ergebnis_erfassen(kuerzel: str, status: Versuchsstatus,",
                                     "      note: Decimal [0..1])",
                                     "+ lade_dashboard_daten(stichtag: date): Kennzahlen",
                                     "+ offene_module(): list[Modul]"])
ks = K("KennzahlenService", [], ["+ berechne(student: Student,", "      stichtag: date): Kennzahlen"])
kz = K("Kennzahlen", ["+ stichtag: date", "+ erreichte_ects: int", "+ gesamt_ects: int", "+ soll_ects: int",
                      "+ tempo: Decimal [0..1]", "+ prognose: date [0..1]", "+ zieltermin: date [0..1]",
                      "+ notendurchschnitt: Decimal [0..1]", "+ restschnitt: Decimal [0..1]",
                      "+ beste_note: Decimal [0..1]", "+ schlechteste_note: Decimal [0..1]",
                      "+ wiederholungen: int", "+ zielstatus: dict[str, Zielstatus]"],
       stereo="DTO", props="{frozen}")
kz.oh = 0                                  # Datenklasse ohne Operationsfach
kz.h = kz.kh + kz.ah
bsp = K("Beispieldaten", ["_+ BESTANDEN: tuple {readOnly}"], ["_+ erstellen(): Student"])
repo = K("StudienRepository", [], ["~+ laden(): Student [0..1]", "~+ speichern(student: Student)"], abstract=True)
sql = K("SqliteStudienRepository", ["- pfad: Path"], ["+ laden(): Student [0..1]", "+ speichern(student: Student)",
                                                     "- verbinden(): Connection"])
d = {n: K(n, nur_name=True, abstract=(n == "Studienziel")) for n in
     ["Student", "Studienziel", "Zeitziel", "Notenziel", "Studiengang", "Semester", "Modul", "Pruefungsleistung",
      "Pruefungsversuch"]}
enums = [K(n, stereo=E) for n in ["Zielstatus", "Abschlussgrad", "Modulstatus", "Versuchsstatus", "Pruefungsform"]]
notiz = Notiz(["Composition Root:", "erzeugt Repository,", "Service, Controller", "und Views; nutzt bei",
               "leerer Datenbank", "Beispieldaten"], 0, 0)

# --- Positionen
G = 22                                    # Abstand zwischen Paketen
PY = 0                                    # Oberkante der oberen Pakete
P1x = 0
app.at(P1x + 150, PY + 34)
notiz.x, notiz.y = P1x + 12, PY + 28
app.at(max(app.x, notiz.x + notiz.w + 24), PY + 34)
dview.at(P1x + 12, PY + 168)
eview.at(dview.x + dview.w + 22, PY + 168)
fabrik.at(P1x + 12, dview.y + dview.h + 44)
P1w = max(eview.x + eview.w, fabrik.x + fabrik.w, app.x + app.w) + 12 - P1x
P2x = P1x + P1w + G
ctrl.at(P2x + 12, PY + 34)
ks.at(P2x + 12, ctrl.y + ctrl.h + 40)
fabrik.at(P1x + 12, max(fabrik.y, ks.y + ks.h + 40))
kz.at(ks.x + ks.w + 78, ctrl.y + ctrl.h + 40)
P2w = max(ctrl.x + ctrl.w, kz.x + kz.w) + 12 - P2x
P3x = P2x + P2w + G
repo.at(P3x + 12, PY + 80)
sql.at(P3x + 12, PY + 210)
bsp.at(P3x + 12, sql.y + sql.h + 40)
P3w = max(repo.w, sql.w, bsp.w, tw("repository.py, beispieldaten.py (Repository)", bold=True, size=10.5) - 4) + 24
TOPH = max(fabrik.y + fabrik.h, kz.y + kz.h, bsp.y + bsp.h) + 12 - PY
W = P3x + P3w

DY = PY + TOPH + 30                       # Oberkante Domain-Paket
R1 = DY + 34                              # Zeile 1
R2 = R1 + 92                              # Zeile 2
x = 12
for e in enums:
    e.at(x, R1)
    x += e.w + 12
lane_st = ks.x + ks.w + 12                 # senkrechte Linie Controller -> Student
d["Student"].at(lane_st - d["Student"].w * 0.35, R1 + 6)
kette = ["Studiengang", "Semester", "Modul", "Pruefungsleistung", "Pruefungsversuch"]
lucken = [60, 60, 60, 95]
x = 150
for i, n in enumerate(kette):
    d[n].at(x, R2)
    x += d[n].w + (lucken[i] if i < len(lucken) else 0)
d["Zeitziel"].at(x + 50, R2)
d["Notenziel"].at(d["Zeitziel"].x + d["Zeitziel"].w + 40, R2)
gx = (d["Zeitziel"].cx() + d["Notenziel"].cx()) / 2
d["Studienziel"].at(gx - d["Studienziel"].w / 2, R1 + 6)
W = max(W, d["Notenziel"].x + d["Notenziel"].w + 12)
DH = R2 + d["Semester"].h + 14 - DY
H = DY + DH + 2

pakete = [Paket("app.py, views.py, diagramme.py (Application, Views)", P1x, PY, P1w, TOPH),
          Paket("controller.py, service.py (Controller, Service, DTO)", P2x, PY, P2w, TOPH),
          Paket("repository.py, beispieldaten.py (Repository)", P3x, PY, P3w, TOPH),
          Paket("domain.py (Fachklassen)", 0, DY, W, DH)]

# --- Beziehungen
k = []
# Komposition DashboardApp -> Views
xa = (max(app.x, dview.x) + min(app.x + app.w, dview.x + dview.w)) / 2
k.append(kante([(xa, app.y + app.h), (xa, dview.y)], "comp",
               [(xa + 4, app.y + app.h + 22, "1", "start"), (xa + 4, dview.y - 4, "1", "start")]))
xb = (max(app.x, eview.x) + min(app.x + app.w, eview.x + eview.w)) / 2
k.append(kante([(xb, app.y + app.h), (xb, eview.y)], "comp",
               [(xb + 4, app.y + app.h + 22, "1", "start"), (xb + 4, eview.y - 4, "1", "start")]))
# Notiz an DashboardApp
k.append(kante([(notiz.x + notiz.w, app.y + 20), (app.x, app.y + 20)], "note"))
# DashboardApp -> DashboardController
ya = app.y + 18
k.append(kante([(app.x + app.w, ya), (ctrl.x, ya)], "assoc", [(P2x - 5, ya - 4, "- controller 1", "end")]))
# DashboardApp ..> SqliteStudienRepository (Wahl der Speicherung)
l2 = P2x - G / 2
yc = PY + TOPH + 12
ys = sql.cy()
k.append(kante([(app.x + app.w, app.y + app.h - 10), (l2, app.y + app.h - 10), (l2, yc), (P3x - G / 2, yc),
                (P3x - G / 2, ys), (sql.x, ys)], "dep", [(kz.cx(), yc - 4, "«create»", "middle")]))
# DashboardView ..> DiagrammFabrik
xf = dview.x + 60
k.append(kante([(xf, dview.y + dview.h), (xf, fabrik.y)], "dep", [(xf + 4, fabrik.y - 14, "«use»", "start")]))
# DashboardView ..> Kennzahlen
yk = ks.y + ks.h + 14
xv = dview.x + dview.w - 40
k.append(kante([(xv, dview.y + dview.h), (xv, yk), (kz.x, yk)], "dep",
               [(fabrik.x + fabrik.w + 30, yk - 4, "«use»", "start")]))
# ErfassungView ..> DashboardController
xe = eview.x + eview.w - 30
yd = ctrl.y + ctrl.h - 30
k.append(kante([(xe, eview.y), (xe, yd), (ctrl.x, yd)], "dep", [(xe + 6, yd - 4, "«use»", "start")]))
# DashboardController -> KennzahlenService
xks = ks.x + 40
k.append(kante([(xks, ctrl.y + ctrl.h), (xks, ks.y)], "assoc", [(xks + 4, ks.y - 6, "- service 1", "start")]))
# KennzahlenService ..> Kennzahlen
yks = ks.y + ks.h / 2 + 4
k.append(kante([(ks.x + ks.w, yks), (kz.x, yks)], "dep", [(lane_st + 4, yks - 4, "«create»", "start")]))
# DashboardController -> StudienRepository
yr = ctrl.y + 20
xr = repo.cx()
k.append(kante([(ctrl.x + ctrl.w, yr), (xr, yr), (xr, repo.y)], "assoc",
               [(xr + 5, repo.y - 8, "- repository 1", "start")]))
# Generalisierung
k.append(kante([(sql.cx(), sql.y), (repo.cx(), repo.y + repo.h)], "gen"))
# DashboardController -> Student
st = d["Student"]
k.append(kante([(lane_st, ctrl.y + ctrl.h), (lane_st, st.y)], "assoc",
               [(lane_st - 5, st.y - 10, "+ student 0..1 {readOnly}", "end")]))
# Beispieldaten ..> Student
xs2 = st.x + st.w * 0.8
k.append(kante([(bsp.cx(), bsp.y + bsp.h), (bsp.cx(), DY + 29), (xs2, DY + 29), (xs2, st.y)], "dep",
               [((bsp.cx() + xs2) / 2, DY + 26, "«create»", "middle")]))
# DiagrammFabrik ..> Kennzahlen
yfk = fabrik.y + fabrik.h - 14
k.append(kante([(fabrik.x + fabrik.w, yfk), (kz.x, yfk)], "dep",
               [(fabrik.x + fabrik.w + 30, yfk - 4, "«use»", "start")]))
# Paketabhängigkeiten ..> domain
for xq in (P2x + 30, P3x + 30):
    k.append(kante([(xq, PY + TOPH), (xq, DY + 16)], "dep", [(xq + 5, PY + TOPH + 29, "«use»", "start")]))
xp = tw("domain.py (Fachklassen; vollständig in Anhang B)", bold=True, size=10.5) + 30
k.append(kante([(xp, PY + TOPH), (xp, DY + 16)], "dep", [(xp + 5, PY + TOPH + 18, "«use»", "start")]))
# Fachklassen
sz = d["Studienziel"]
k.append(kante([(st.x + st.w, st.cy()), (sz.x, sz.cy())], "comp",
               [(st.x + st.w + 18, st.cy() - 4, "1", "start"), (sz.x - 4, sz.cy() - 4, "0..*", "end")]))
yg = R2 - 22
for n in ("Zeitziel", "Notenziel"):
    c = d[n]
    k.append(kante([(c.cx(), c.y), (c.cx(), yg), (sz.cx(), yg), (sz.cx(), sz.y + sz.h)], "gen"))
sg = d["Studiengang"]
xst = st.x + st.w * 0.3
k.append(kante([(xst, st.y + st.h), (xst, yg), (sg.cx(), yg), (sg.cx(), sg.y)], "assoc",
               [(xst - 4, st.y + st.h + 12, "0..*", "end"), (sg.cx() + 8, sg.y - 4, "1", "start"),
                ((xst + sg.cx()) / 2, yg - 4, "◂ studiert", "middle")]))
mult = [("1", "0..*"), ("1", "0..*"), ("1", "1"), ("1", "0..3 {ordered}")]
for i in range(4):
    a, b = d[kette[i]], d[kette[i + 1]]
    yy = a.cy()
    k.append(kante([(a.x + a.w, yy), (b.x, yy)], "comp",
                   [(a.x + a.w + 17, yy - 4, mult[i][0], "start"), (b.x - 3, yy + 12, mult[i][1], "end")]))

teile = [p.svg() for p in pakete] + k + [c.svg() for c in
         [app, dview, eview, fabrik, ctrl, ks, kz, bsp, repo, sql] + list(d.values()) + enums] + [notiz.svg()]
(OUT / "architektur.svg").write_text(dokument(round(W + 2), round(H), teile), encoding="utf-8")
print("architektur.svg:", round(W), "x", round(H))


# Fachklassen-Diagramm
st = K("Student", ["- name: str", "- matrikelnummer: str", "- studienbeginn: date"],
       ["+ zeitziel_hinzufuegen(ziel_dauer_monate: int): Zeitziel",
        "+ notenziel_hinzufuegen(zielnote: Decimal): Notenziel"])
sz = K("Studienziel", ["- bezeichnung: str"], ["~+ bewerte(st: Student, stichtag: date): Zielstatus"], abstract=True)
zz = K("Zeitziel", ["- ziel_dauer_monate: int", "_+ TOLERANZ_MONATE: int = 3 {readOnly}",
                    "_+ MAX_PROGNOSE_MONATE: int = 1200 {readOnly}"],
       ["+ bewerte(st: Student, stichtag: date): Zielstatus", "+ zieltermin(st: Student): date",
        "+ prognose_abschluss(st: Student, stichtag: date): date [0..1]"])
nz = K("Notenziel", ["- zielnote: Decimal"], ["+ bewerte(st: Student, stichtag: date): Zielstatus",
                                             "+ benoetigter_restschnitt(st: Student): Decimal [0..1]"])
sg = K("Studiengang", ["- bezeichnung: str", "- abschluss: Abschlussgrad", "- gesamt_ects: int",
                       "- regelstudienzeit_monate: int"],
       ["+ semester_hinzufuegen(nummer: int): Semester", "+ alle_module(): Iterator[Modul]",
        "+ modul_finden(kuerzel: str): Modul", "+ erreichte_ects(): int", "+ offene_benotete_ects(): int",
        "+ benotete_module(): list[tuple[Decimal, int]]", "+ notendurchschnitt(): Decimal [0..1]"])
se = K("Semester", ["- nummer: int"], ["+ modul_hinzufuegen(kuerzel: str, titel: str, ects: int,",
                                       "      form: Pruefungsform, benotet: bool): Modul", "+ ects_summe(): int"])
mo = K("Modul", ["- kuerzel: str", "- titel: str", "- ects: int", "+ / status: Modulstatus"], [])
pl = K("Pruefungsleistung", ["- form: Pruefungsform", "- benotet: bool", "+ / endnote: Decimal [0..1]",
                             "_+ MAX_VERSUCHE: int = 3 {readOnly}"],
       ["+ versuch_hinzufuegen(pruefungstermin: date [0..1]): Pruefungsversuch"])
pv = K("Pruefungsversuch", ["- versuch_nr: int", "- pruefungstermin: date [0..1]", "- status: Versuchsstatus",
                            "- note: Decimal [0..1]"],
       ["+ ergebnis_erfassen(status: Versuchsstatus, note: Decimal [0..1])"])
lit = {"Zielstatus": ["IM_PLAN", "GEFAEHRDET", "VERFEHLT"],
       "Abschlussgrad": ["BACHELOR_OF_SCIENCE", "BACHELOR_OF_ARTS", "BACHELOR_OF_ENGINEERING", "MASTER_OF_SCIENCE",
                         "MASTER_OF_ARTS"],
       "Modulstatus": ["OFFEN", "ANGEMELDET", "IN_BEARBEITUNG", "BESTANDEN", "NICHT_BESTANDEN",
                       "ENDGUELTIG_NICHT_BESTANDEN"],
       "Versuchsstatus": ["ANGEMELDET", "IN_BEARBEITUNG", "BESTANDEN", "NICHT_BESTANDEN"],
       "Pruefungsform": ["KLAUSUR", "HAUSARBEIT", "FALLSTUDIE", "PORTFOLIO", "PROJEKTBERICHT", "WORKBOOK",
                         "FACHPRAESENTATION", "MUENDLICHE_PRUEFUNG"]}
en = {n: K(n, werte, ["+ / ist_bewertet: bool"] if n == "Versuchsstatus" else None, stereo=E)
      for n, werte in lit.items()}

# Positionen
st.at(0, 0)
sz.at(st.w + 120, 0)
sg.at(0, st.h + 50)
zz.at(sg.x + sg.w + 30, sz.y + sz.h + 50)
nz.at(zz.x + zz.w + 30, zz.y)
se.at(0, max(sg.y + sg.h + 45, zz.y + zz.h + 75))
mo.at(se.x + se.w + 70, se.y)
pl.at(mo.x + mo.w + 60, se.y)
pv.at(pl.x, pl.y + pl.h + 48)
EX = max(nz.x + nz.w, pl.x + pl.w) + 30
y = 0
for n in ["Zielstatus", "Abschlussgrad", "Versuchsstatus"]:
    en[n].at(EX, y)
    y += en[n].h + 14
en["Modulstatus"].at(0, se.y + se.h + 30)
en["Pruefungsform"].at(en["Modulstatus"].w + 14, se.y + se.h + 30)
n1 = Notiz(["{status und endnote werden aus", "den Prüfungsversuchen abgeleitet}"], 0, 0)
n1.x, n1.y = mo.x - 40, se.y - n1.h - 28
n2 = Notiz(["{note nur bei bewertetem status;", "benotet: BESTANDEN 1,0 bis 4,0,", "NICHT_BESTANDEN 5,0;",
            "unbenotet: keine note}"], 0, 0)
n2.x, n2.y = pv.x + pv.w + 30, pv.y + 10
W2 = max(EX + max(en[n].w for n in ["Zielstatus", "Abschlussgrad", "Versuchsstatus"]), n2.x + n2.w) + 2
H2 = max(pv.y + pv.h, n2.y + n2.h, en["Pruefungsform"].y + en["Pruefungsform"].h) + 2

k = []
k.append(kante([(st.x + st.w, st.y + 30), (sz.x, st.y + 30)], "comp",
               [(st.x + st.w + 18, st.y + 26, "1", "start"), (sz.x - 4, st.y + 26, "0..*", "end")]))
yg = zz.y - 25
for c in (zz, nz):
    k.append(kante([(c.cx(), c.y), (c.cx(), yg), (sz.cx(), yg), (sz.cx(), sz.y + sz.h)], "gen"))
xs = 60
k.append(kante([(xs, st.y + st.h), (xs, sg.y)], "assoc",
               [(xs + 4, st.y + st.h + 13, "0..*", "start"), (xs + 8, sg.y - 4, "1", "start"),
                (xs - 6, (st.y + st.h + sg.y) / 2 + 4, "studiert ▾", "end")]))
k.append(kante([(xs, sg.y + sg.h), (xs, se.y)], "comp",
               [(xs + 4, sg.y + sg.h + 23, "1", "start"), (xs + 4, se.y - 4, "0..*", "start")]))
yy = se.y + 22
k.append(kante([(se.x + se.w, yy), (mo.x, yy)], "comp",
               [(se.x + se.w + 18, yy - 4, "1", "start"), (mo.x - 4, yy - 4, "0..*", "end")]))
k.append(kante([(mo.x + mo.w, yy), (pl.x, yy)], "comp",
               [(mo.x + mo.w + 18, yy - 4, "1", "start"), (pl.x - 4, yy - 4, "1", "end")]))
xv = pl.x + 60
k.append(kante([(xv, pl.y + pl.h), (xv, pv.y)], "comp",
               [(xv + 4, pl.y + pl.h + 24, "1", "start"), (xv + 4, pv.y - 4, "0..3 {ordered}", "start")]))
k.append(kante([(mo.cx(), mo.y), (mo.cx(), n1.y + n1.h)], "note"))
k.append(kante([(pl.x + 20, pl.y), (pl.x + 20, n1.y + n1.h / 2), (n1.x + n1.w, n1.y + n1.h / 2)], "note"))
k.append(kante([(pv.x + pv.w, n2.y + 20), (n2.x, n2.y + 20)], "note"))
teile = k + [c.svg() for c in [st, sz, zz, nz, sg, se, mo, pl, pv] + list(en.values())] + [n1.svg(), n2.svg()]
(OUT / "fachklassen.svg").write_text(dokument(round(W2), round(H2), teile), encoding="utf-8")
print("fachklassen.svg:", round(W2), "x", round(H2))
