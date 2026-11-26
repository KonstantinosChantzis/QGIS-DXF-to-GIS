"""Einfache Übersetzung (Deutsch / Englisch). Texte im Code sind deutsch;
ist QGIS nicht auf Deutsch eingestellt, wird EN verwendet."""

from qgis.core import QgsSettings

EN = {
    "DXF-zu-GIS – DXF nach GeoPackage mit Layer- und Feldzuordnung":
        "DXF-zu-GIS – DXF to GeoPackage with layer and field mapping",
    "DXF-Datei:": "DXF file:",
    "Durchsuchen…": "Browse…",
    "DXF lesen": "Read DXF",
    "Ziellayer leer lassen = DXF-Layer wird nicht übernommen. "
    "Mehrere DXF-Layer können in denselben Ziellayer gehen.":
        "Leave the target layer empty = the DXF layer is not converted. "
        "Several DXF layers can go into the same target layer.",
    "DXF-Layer": "DXF layer",
    "Objekte": "Features",
    "Geometrie": "Geometry",
    "Ziellayer": "Target layer",
    "Als Fläche": "As polygon",
    "Zuordnung laden…": "Load mapping…",
    "Zuordnung speichern…": "Save mapping…",
    "Zuordnung laden": "Load mapping",
    "Zuordnung speichern": "Save mapping",
    "Layer-Zuordnung": "Layer mapping",
    "DXF-Feld": "DXF field",
    "Zielfeld": "Target field",
    "Übernehmen": "Keep",
    "Höhe (Z) bei Punkten als Feld 'hoehe' speichern": "Save the height (Z) of points in the field 'hoehe'",
    "Feldzuordnung": "Field mapping",
    "Optionen und Ausgabe": "Options and output",
    "Koordinatensystem der DXF:": "Coordinate system of the DXF:",
    "Toleranz geschlossene Linie:": "Tolerance closed line:",
    "Z-Werte in der Geometrie behalten (3D)": "Keep Z values in the geometry (3D)",
    "Ergebnis in das Projekt laden": "Load the result into the project",
    "Ausgabe GeoPackage:": "Output GeoPackage:",
    "Umwandeln": "Convert",
    "Schließen": "Close",
    "Ausgabelayer": "Output layer",
    "Doppelklick auf eine Zeile zoomt zum Layer.": "Double-click a row to zoom to the layer.",
    "DXF-Datei öffnen": "Open DXF file",
    "GeoPackage speichern": "Save GeoPackage",
    "Punkt": "Point",
    "Linie": "Line",
    "Fläche": "Polygon",
    "ohne": "none",
    "Bitte eine vorhandene DXF-Datei auswählen.": "Please select an existing DXF file.",
    "Die DXF-Datei konnte nicht gelesen werden: {path}": "The DXF file could not be read: {path}",
    "{n} Objekte in {k} DXF-Layern gelesen.": "{n} features read in {k} DXF layers.",
    "Zuordnung konnte nicht gelesen werden: {msg}": "Mapping could not be read: {msg}",
    "Zuordnung geladen: {n} DXF-Layer": "Mapping loaded: {n} DXF layers",
    "Bitte zuerst die DXF-Datei lesen.": "Please read the DXF file first.",
    "Zuordnung gespeichert: {path}": "Mapping saved: {path}",
    "Bitte eine Ausgabedatei (GeoPackage) angeben.": "Please enter an output file (GeoPackage).",
    "Feldzuordnung prüfen: {msg}": "Check the field mapping: {msg}",
    "Kein DXF-Layer hat einen Ziellayer.": "No DXF layer has a target layer.",
    "Hinweise:": "Notes:",
    "Export fehlgeschlagen: {msg}": "Export failed: {msg}",
    "übernommen": "converted",
    "übersprungen": "skipped",
}


def is_german():
    loc = QgsSettings().value("locale/userLocale", "") or ""
    if not loc:
        from qgis.PyQt.QtCore import QLocale

        loc = QLocale.system().name()
    return str(loc).lower().startswith("de")


def tr(text, **kwargs):
    if not is_german():
        text = EN.get(text, text)
    return text.format(**kwargs) if kwargs else text
