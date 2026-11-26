"""Logik des DXF-zu-GIS-Plugins in reinem Python (ohne QGIS testbar).

- Namen von Ziellayern und Feldern bereinigen (GeoPackage-tauglich)
- Layer-Zuordnung (DXF-Layer -> Ziellayer, als Fläche ja/nein) lesen und schreiben
- Feldzuordnung (DXF-Feld -> Zielfeld) prüfen
- Geometrieklasse bestimmen, geschlossene Linien erkennen
- Ausgabeplan: welcher Ziellayer bekommt wie viele Objekte, was wird übersprungen
"""

import csv
import math
import re
from collections import Counter, OrderedDict

POINT, LINE, POLYGON = "point", "line", "polygon"
SUFFIX = {POINT: "punkte", LINE: "linien", POLYGON: "flaechen"}

# DXF-Layer, die standardmäßig nicht übernommen werden (Hilfslayer)
SKIP_DEFAULT = ("0", "DEFPOINTS")

# Felder des OGR-DXF-Treibers und Standard-Zuordnung (Quelle, Ziel, übernehmen)
DXF_FIELDS = [
    ("Layer", "dxf_layer", True),
    ("EntityHandle", "handle", True),
    ("Text", "text", True),
    ("Linetype", "linientyp", False),
    ("SubClasses", "dxf_typ", False),
    ("PaperSpace", "papierbereich", False),
]

_LANG = {"lang": "de"}
_EN = {
    "Name ist leer": "name is empty",
    "Name '{name}' ist doppelt": "name '{name}' is used twice",
    "Feldname '{name}' ist reserviert": "field name '{name}' is reserved",
    "{n} offene Linie(n) im Flächen-Layer '{src}' – als Linie übernommen":
        "{n} open line(s) in polygon layer '{src}' – kept as line",
    "{n} Objekt(e) ohne Geometrie übersprungen":
        "{n} feature(s) without geometry skipped",
    "{n} Objekt(e) übernommen in {k} Ziellayer, {s} übersprungen":
        "{n} feature(s) converted into {k} target layer(s), {s} skipped",
}


def set_language(lang):
    _LANG["lang"] = "en" if str(lang).lower().startswith("en") else "de"


def _t(text, **kwargs):
    if _LANG["lang"] == "en":
        text = _EN.get(text, text)
    return text.format(**kwargs) if kwargs else text


# --- Namen ---
_UML = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss",
                      "Ä": "ae", "Ö": "oe", "Ü": "ue"})


def clean_name(name):
    """Bereinigt einen Namen für GeoPackage-Tabellen und Felder:
    klein, Umlaute ersetzt, nur a-z, 0-9 und _, beginnt nicht mit Ziffer."""
    s = str(name or "").strip().translate(_UML).lower()
    s = re.sub(r"[^a-z0-9_]+", "_", s).strip("_")
    s = re.sub(r"_+", "_", s)
    if s and s[0].isdigit():
        s = "l_" + s
    return s[:60]


def default_target(dxf_layer):
    """Vorschlag für den Ziellayer; Hilfslayer bleiben leer (= überspringen)."""
    if str(dxf_layer).strip().upper() in SKIP_DEFAULT:
        return ""
    return clean_name(dxf_layer)


# --- Layer-Zuordnung als CSV (dxf_layer;ziellayer;flaeche) ---
def read_mapping(path):
    """Liest eine Zuordnungsdatei. Rückgabe: {dxf_layer: (ziellayer, als_flaeche)}."""
    result = OrderedDict()
    with open(path, encoding="utf-8-sig", newline="") as fh:
        sample = fh.read(2048)
        fh.seek(0)
        delim = ";" if sample.count(";") >= sample.count(",") else ","
        for i, row in enumerate(csv.reader(fh, delimiter=delim)):
            if not row or not row[0].strip():
                continue
            if i == 0 and row[0].strip().lower() in ("dxf_layer", "dxf-layer", "layer"):
                continue
            target = clean_name(row[1]) if len(row) > 1 else ""
            poly = len(row) > 2 and row[2].strip().lower() in ("1", "ja", "yes", "true", "x")
            result[row[0].strip()] = (target, poly)
    return result


def write_mapping(path, mapping):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["dxf_layer", "ziellayer", "flaeche"])
        for src, (target, poly) in mapping.items():
            w.writerow([src, target, "ja" if poly else "nein"])


# --- Prüfung von Namen ---
RESERVED = ("fid", "geom", "geometry")


def check_targets(mapping):
    """Fehlerliste für ungültige Ziellayer-Namen (leer = überspringen ist erlaubt)."""
    errors = []
    for src, (target, _poly) in mapping.items():
        if target and clean_name(target) != target:
            errors.append(f"{src}: '{target}' -> '{clean_name(target)}'")
    return errors


def check_fields(field_map):
    """field_map: Liste (quelle, ziel, übernehmen). Gibt Fehlertexte zurück."""
    errors, seen = [], set()
    for src, target, keep in field_map:
        if not keep:
            continue
        name = clean_name(target)
        if not name:
            errors.append(f"{src}: " + _t("Name ist leer"))
        elif name in RESERVED:
            errors.append(f"{src}: " + _t("Feldname '{name}' ist reserviert", name=name))
        elif name in seen:
            errors.append(f"{src}: " + _t("Name '{name}' ist doppelt", name=name))
        seen.add(name)
    return errors


# --- Geometrie ---
def geom_class(type_name):
    """Klasse aus einem WKB-Typnamen ('LineStringZ', 'MultiPoint', ...)."""
    t = str(type_name or "").lower()
    if "point" in t:
        return POINT
    if "polygon" in t or "surface" in t:
        return POLYGON
    if "line" in t or "curve" in t:
        return LINE
    return None


def is_closed(coords, tol=0.001):
    """True, wenn eine Linie mit mind. 4 Stützpunkten (Anfang = Ende) geschlossen ist."""
    if len(coords) < 4:
        return False
    (x1, y1), (x2, y2) = coords[0][:2], coords[-1][:2]
    return math.hypot(x2 - x1, y2 - y1) <= tol


def polygon_area(coords):
    """Fläche nach der Gaußschen Trapezformel (für Kennzahlen)."""
    a = 0.0
    for (x1, y1), (x2, y2) in zip(coords, coords[1:] + coords[:1]):
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0


# --- Ausgabeplan ---
def output_class(gclass, as_polygon, closed):
    """Geometrieklasse im Ziel: geschlossene Linien werden zu Flächen, wenn gewünscht."""
    if gclass == LINE and as_polygon and closed:
        return POLYGON
    return gclass


def plan(records, mapping):
    """records: Liste (dxf_layer, geometrieklasse oder None, geschlossen).
    mapping: {dxf_layer: (ziellayer, als_flaeche)}.

    Rückgabe: (assign, counts, skipped, warnings)
    - assign: Liste je Record mit Name des Ausgabelayers oder None
    - counts: OrderedDict {ausgabelayer: (klasse, anzahl)}
    - skipped: Counter {dxf_layer: anzahl}
    - warnings: Liste von Texten
    """
    classes = {}
    open_lines = Counter()
    no_geom = 0
    targets = []
    for src, gcl, closed in records:
        target, poly = mapping.get(src, ("", False))
        if not target or gcl is None:
            targets.append(None)
            if target and gcl is None:
                no_geom += 1
            continue
        ocl = output_class(gcl, poly, closed)
        if poly and gcl == LINE and not closed:
            open_lines[src] += 1
        targets.append((target, ocl))
        classes.setdefault(target, set()).add(ocl)

    def name(target, ocl):
        if len(classes[target]) == 1:
            return target
        return f"{target}_{SUFFIX[ocl]}"

    assign, counts, skipped = [], OrderedDict(), Counter()
    for (src, _gcl, _closed), tc in zip(records, targets):
        if tc is None:
            assign.append(None)
            skipped[src] += 1
            continue
        out = name(*tc)
        assign.append(out)
        cls, n = counts.get(out, (tc[1], 0))
        counts[out] = (cls, n + 1)
    warnings = [
        _t("{n} offene Linie(n) im Flächen-Layer '{src}' – als Linie übernommen", n=n, src=s)
        for s, n in open_lines.items()
    ]
    if no_geom:
        warnings.append(_t("{n} Objekt(e) ohne Geometrie übersprungen", n=no_geom))
    return assign, counts, skipped, warnings


def summary(counts, skipped):
    n = sum(c for _cls, c in counts.values())
    return _t("{n} Objekt(e) übernommen in {k} Ziellayer, {s} übersprungen",
              n=n, k=len(counts), s=sum(skipped.values()))
