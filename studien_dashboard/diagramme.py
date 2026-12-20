"""Diagramme des Dashboards (Plotly).

Die DiagrammFabrik baut die beiden Diagramme der mittleren Dashboard-Reihe.
Sie liest nur aus den Fachobjekten und dem Kennzahlen-Objekt und ändert nichts.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import plotly.graph_objects as go

from .domain import Modulstatus, Student, Versuchsstatus, monate_addieren
from .service import Kennzahlen

# Zwei Farben, die auch bei Farbsehschwäche gut unterscheidbar sind.
# Zusätzlich unterscheiden Linienart und Legende die Reihen.
BLAU = "#2a78d6"
ORANGE = "#eb6834"
GRAU = "#8a8984"


def _bestanden_am(student: Student) -> list[tuple[date, int]]:
    """(Datum, ECTS) aller bestandenen Module, nach Datum sortiert.

    Fehlt der Termin des bestandenen Versuchs, zählt das Modul ab Studienbeginn.
    """
    eintraege = []
    for modul in student.studiengang.alle_module():
        if modul.status is not Modulstatus.BESTANDEN:
            continue
        versuch = next(v for v in modul.pruefungsleistung.versuche if v.status is Versuchsstatus.BESTANDEN)
        eintraege.append((versuch.pruefungstermin or student.studienbeginn, modul.ects))
    return sorted(eintraege)


class DiagrammFabrik:
    """Erzeugt die Plotly-Figuren für Studienfortschritt und Noten."""

    @staticmethod
    def fortschritt(daten: Kennzahlen, student: Student) -> go.Figure:
        """Liniendiagramm: kumulierte ECTS (Ist), Soll-Verlauf und Prognose."""
        sg = student.studiengang
        beginn = student.studienbeginn
        # letzter Tag der Regelstudienzeit, z. B. 30.09.2028 bei Beginn am 01.10.2025
        soll_ende = monate_addieren(beginn, sg.regelstudienzeit_monate) - timedelta(days=1)

        ist_x, ist_y, summe = [beginn], [0], 0
        for tag, ects in _bestanden_am(student):
            summe += ects
            ist_x.append(tag)
            ist_y.append(summe)
        ist_x.append(max(daten.stichtag, ist_x[-1]))
        ist_y.append(summe)

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=[beginn, soll_ende], y=[0, sg.gesamt_ects], mode="lines", name="Soll",
            line={"color": GRAU, "width": 2, "dash": "dash"},
            hovertemplate="Soll: %{y} ECTS am %{x|%d.%m.%Y}<extra></extra>"))
        fig.add_trace(go.Scatter(
            x=ist_x, y=ist_y, mode="lines", name="Ist", line={"color": BLAU, "width": 2, "shape": "hv"},
            hovertemplate="Ist: %{y} ECTS am %{x|%d.%m.%Y}<extra></extra>"))
        rechts = soll_ende
        if daten.prognose is not None and summe < sg.gesamt_ects:       # nach dem Abschluss keine Prognose
            fig.add_trace(go.Scatter(
                x=[daten.stichtag, daten.prognose], y=[summe, sg.gesamt_ects], mode="lines+markers",
                name="Prognose bei aktuellem Tempo", line={"color": BLAU, "width": 2, "dash": "dot"},
                marker={"size": [0, 8], "color": BLAU},
                hovertemplate="Prognose: %{y} ECTS bis %{x|%m/%Y}<extra></extra>"))
            rechts = max(rechts, daten.prognose)

        # Stichtag als Linie über add_shape, Beschriftung getrennt (funktioniert auch bei Datumsachsen)
        fig.add_shape(type="line", x0=daten.stichtag, x1=daten.stichtag, y0=0, y1=1, yref="paper",
                      line={"color": GRAU, "width": 1, "dash": "dot"})
        fig.add_annotation(x=daten.stichtag, y=1, yref="paper", text="Stichtag", showarrow=False,
                           xanchor="left", yanchor="top", xshift=4)
        fig.update_layout(height=320, margin={"l": 10, "r": 10, "t": 10, "b": 10}, hovermode="closest",
                          legend={"orientation": "h", "y": -0.18, "x": 0})
        fig.update_xaxes(range=[beginn, rechts], tickformat="%m/%y", showgrid=False)
        fig.update_yaxes(range=[0, sg.gesamt_ects * 1.05], title_text="ECTS")
        return fig

    @staticmethod
    def noten(student: Student, zielnote: Decimal | None) -> go.Figure:
        """Balkendiagramm: Note jedes benoteten Moduls im Vergleich zur Zielnote.

        Die Achse läuft von 4,0 (unten) bis 1,0 (oben), damit ein höherer Balken
        eine bessere Note zeigt. Module schlechter als die Zielnote sind orange.
        """
        module = []
        for modul in student.studiengang.alle_module():
            note = modul.pruefungsleistung.endnote
            if note is None:
                continue
            versuch = next(v for v in modul.pruefungsleistung.versuche if v.status is Versuchsstatus.BESTANDEN)
            module.append((versuch.pruefungstermin or student.studienbeginn, modul.kuerzel, modul.titel, note))
        module.sort()

        fig = go.Figure()
        if zielnote is None:                                 # ohne Notenziel: eine einzige Reihe
            reihen = [("Note", BLAU, module)]
        else:
            reihen = [("Note im Ziel", BLAU, [m for m in module if m[3] <= zielnote]),
                      ("schlechter als Ziel", ORANGE, [m for m in module if m[3] > zielnote])]
        for name, farbe, auswahl in reihen:
            if not auswahl:
                continue
            fig.add_trace(go.Bar(
                x=[m[1] for m in auswahl],
                y=[float(m[3]) - 4.0 for m in auswahl],         # Balken beginnt bei 4,0
                base=4.0, name=name, marker={"color": farbe},
                customdata=[[m[2], f"{m[3]:.1f}".replace(".", ",")] for m in auswahl],
                hovertemplate="%{customdata[0]}: Note %{customdata[1]}<extra></extra>"))
        if zielnote is not None:
            fig.add_hline(y=float(zielnote), line={"color": GRAU, "width": 2, "dash": "dash"},
                          annotation_text=f"Zielnote {zielnote:.1f}".replace(".", ","),
                          annotation_position="top right")
        fig.update_layout(height=320, margin={"l": 10, "r": 10, "t": 10, "b": 10}, bargap=0.25, barmode="overlay",
                          legend={"orientation": "h", "y": -0.18, "x": 0})
        fig.update_xaxes(categoryorder="array", categoryarray=[m[1] for m in module])
        fig.update_yaxes(range=[4.0, 1.0], tickvals=[1, 2, 3, 4], ticktext=["1,0", "2,0", "3,0", "4,0"],
                         title_text="Note")
        return fig
