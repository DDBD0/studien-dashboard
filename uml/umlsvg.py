"""Kleiner UML-Zeichner: Klassen, Pakete, Notizen und rechtwinklige Beziehungen als SVG.

Positionen werden von Hand vorgegeben, damit das Diagramm übersichtlich bleibt.
Einheit: pt (Schriftgröße 11 pt im Original, beim Einbinden skaliert).
Zum Messen der Textbreiten werden Pillow und die Schrift Liberation Sans benötigt.
"""
from html import escape

from PIL import ImageFont

FD = "/usr/share/fonts/truetype/liberation/"
FS = 11
LH = 13.5           # Zeilenhöhe in den Fächern
PAD = 5
_F = {}


def font(bold=False, italic=False, size=FS):
    key = (bold, italic, size)
    if key not in _F:
        name = "LiberationSans-" + ({(0, 0): "Regular", (1, 0): "Bold", (0, 1): "Italic",
                                     (1, 1): "BoldItalic"}[(int(bold), int(italic))]) + ".ttf"
        _F[key] = ImageFont.truetype(FD + name, size * 10)
    return _F[key]


def tw(text, bold=False, italic=False, size=FS):
    return font(bold, italic, size).getlength(text) / 10


class Klasse:
    def __init__(self, name, attrs=None, ops=None, stereo=None, abstract=False, props=None, nur_name=False):
        self.name, self.attrs, self.ops = name, attrs or [], ops or []
        self.stereo, self.abstract, self.props, self.nur_name = stereo, abstract, props, nur_name
        self.literale = stereo == "enumeration"
        kopf = [tw(name, bold=True, italic=abstract)]
        if stereo:
            kopf.append(tw(f"«{stereo}»", size=10))
        if props:
            kopf.append(tw(props, size=10))
        zeilen = [tw(z.lstrip("~_"), italic=z.startswith("~")) for z in self.attrs + self.ops]
        self.w = max(kopf + zeilen) + 2 * PAD + 6
        self.kh = 8 + 13 + (12 if stereo else 0) + (12 if props else 0)
        if nur_name or (self.literale and not self.attrs):
            self.h = self.kh
        else:
            self.ah = max(1, len(self.attrs)) * LH + 6 if self.attrs else 9
            self.oh = (len(self.ops) * LH + 6 if self.ops else 9) if not self.literale else \
                (len(self.ops) * LH + 6 if self.ops else 0)
            self.h = self.kh + self.ah + self.oh
        self.x = self.y = 0

    def at(self, x, y):
        self.x, self.y = x, y
        return self

    # Ankerpunkte
    def top(self, f=0.5): return (self.x + f * self.w, self.y)
    def bottom(self, f=0.5): return (self.x + f * self.w, self.y + self.h)
    def left(self, f=0.5): return (self.x, self.y + f * self.h)
    def right(self, f=0.5): return (self.x + self.w, self.y + f * self.h)
    def cx(self): return self.x + self.w / 2
    def cy(self): return self.y + self.h / 2

    def svg(self):
        x, y, w = self.x, self.y, self.w
        o = [f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{self.h:.1f}" fill="#fff" stroke="#000" '
             f'stroke-width="0.9"/>']
        cy = y + 6
        if self.stereo:
            cy += 10
            o.append(_t(x + w / 2, cy, f"«{self.stereo}»", size=10, anchor="middle"))
        cy += 12
        o.append(_t(x + w / 2, cy, self.name, bold=True, italic=self.abstract, anchor="middle"))
        if self.props:
            cy += 12
            o.append(_t(x + w / 2, cy, self.props, size=10, anchor="middle"))
        if self.h == self.kh:
            return "\n".join(o)
        yy = y + self.kh
        o.append(_l(x, yy, x + w, yy))
        for i, z in enumerate(self.attrs):
            o.append(_zeile(x + PAD, yy + 3 + (i + 1) * LH - 3.5, z))
        if not self.literale or self.ops:
            yy += self.ah
            o.append(_l(x, yy, x + w, yy))
            for i, z in enumerate(self.ops):
                o.append(_zeile(x + PAD, yy + 3 + (i + 1) * LH - 3.5, z))
        return "\n".join(o)


def _t(x, y, s, bold=False, italic=False, size=FS, anchor="start", under=False):
    st = (' font-weight="bold"' if bold else "") + (' font-style="italic"' if italic else "")
    t = (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}"{st} text-anchor="{anchor}" '
         f'xml:space="preserve">{escape(s)}</text>')
    if under:
        w = tw(s, bold, italic, size)
        x0 = x - (w / 2 if anchor == "middle" else 0)
        t += _l(x0, y + 3.0, x0 + w, y + 3.0, sw=0.6)
    return t


def _zeile(x, y, z):
    if z.startswith("~"):
        return _t(x, y, z[1:], italic=True)
    if z.startswith("_"):
        return _t(x, y, z[1:], under=True)
    return _t(x, y, z)


def _l(x1, y1, x2, y2, sw=0.9, dash=False):
    d = ' stroke-dasharray="5,3"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#000" stroke-width="{sw}"{d}/>'


class Paket:
    def __init__(self, titel, x, y, w, h):
        self.titel, self.x, self.y, self.w, self.h = titel, x, y, w, h

    def svg(self):
        tb = tw(self.titel, bold=True, size=10.5) + 12
        x, y = self.x, self.y
        return (f'<rect x="{x}" y="{y + 16}" width="{self.w}" height="{self.h - 16}" fill="none" stroke="#444" '
                f'stroke-width="0.9"/>'
                f'<rect x="{x}" y="{y}" width="{tb:.1f}" height="16" fill="none" stroke="#444" stroke-width="0.9"/>'
                + _t(x + 6, y + 12, self.titel, bold=True, size=10.5))


class Notiz:
    def __init__(self, zeilen, x, y):
        self.zeilen, self.x, self.y = zeilen, x, y
        self.w = max(tw(z, size=10) for z in zeilen) + 18
        self.h = len(zeilen) * 12.5 + 8

    def top(self, f=0.5): return (self.x + f * self.w, self.y)
    def bottom(self, f=0.5): return (self.x + f * self.w, self.y + self.h)
    def left(self, f=0.5): return (self.x, self.y + f * self.h)
    def right(self, f=0.5): return (self.x + self.w, self.y + f * self.h)

    def svg(self):
        x, y, w, h, k = self.x, self.y, self.w, self.h, 8
        o = [f'<path d="M{x},{y} H{x + w - k} L{x + w},{y + k} V{y + h} H{x} Z M{x + w - k},{y} V{y + k} H{x + w}" '
             f'fill="#fff" stroke="#000" stroke-width="0.9"/>']
        for i, z in enumerate(self.zeilen):
            o.append(_t(x + 6, y + 13 + i * 12.5, z, size=10))
        return "\n".join(o)


def kante(punkte, art, labels=()):
    """art: assoc (offener Pfeil), dep (gestrichelt, offener Pfeil), comp (Raute am Start),
    gen (leeres Dreieck am Ende), note (gestrichelt, ohne Spitze).
    labels: (x, y, text, anchor)."""
    dash = art in ("dep", "note")
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in punkte)
    d = ' stroke-dasharray="5,3"' if dash else ""
    o = [f'<polyline points="{pts}" fill="none" stroke="#000" stroke-width="0.9"{d}/>']
    (x1, y1), (x0, y0) = punkte[-1], punkte[-2]
    if art in ("assoc", "dep"):
        o.append(_spitze(x0, y0, x1, y1, "offen"))
    elif art == "gen":
        o.append(_spitze(x0, y0, x1, y1, "dreieck"))
    elif art == "comp":
        (a1, b1), (a0, b0) = punkte[0], punkte[1]
        o.append(_spitze(a0, b0, a1, b1, "raute"))
    for lx, ly, txt, anc in labels:
        o.append(_t(lx, ly, txt, size=10, anchor=anc))
    return "\n".join(o)


def _spitze(x0, y0, x1, y1, typ):
    import math
    a = math.atan2(y1 - y0, x1 - x0)
    def p(laenge, da):
        return (x1 - laenge * math.cos(a + da), y1 - laenge * math.sin(a + da))
    if typ == "offen":
        (ax, ay), (bx, by) = p(9, 0.42), p(9, -0.42)
        return (f'<polyline points="{ax:.1f},{ay:.1f} {x1:.1f},{y1:.1f} {bx:.1f},{by:.1f}" '
                'fill="none" stroke="#000" stroke-width="0.9"/>')
    if typ == "dreieck":
        (ax, ay), (bx, by) = p(11, 0.5), p(11, -0.5)
        return (f'<polygon points="{ax:.1f},{ay:.1f} {x1:.1f},{y1:.1f} {bx:.1f},{by:.1f}" '
                'fill="#fff" stroke="#000" stroke-width="0.9"/>')
    (ax, ay), (bx, by) = p(7, 0.5), p(7, -0.5)
    cx, cy = x1 - 14 * math.cos(a), y1 - 14 * math.sin(a)
    return (f'<polygon points="{x1:.1f},{y1:.1f} {ax:.1f},{ay:.1f} {cx:.1f},{cy:.1f} {bx:.1f},{by:.1f}" '
            f'fill="#000" stroke="#000" stroke-width="0.9"/>')


def dokument(w, h, teile):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}pt" height="{h}pt" viewBox="0 0 {w} {h}" '
            f'font-family="Liberation Sans, Arial, sans-serif">\n<rect width="{w}" height="{h}" fill="#fff"/>\n'
            + "\n".join(teile) + "\n</svg>\n")
