# QGIS DXF-zu-GIS – CAD (DXF) to GeoPackage with Layer and Field Mapping

[English](#qgis-dxf-zu-gis--cad-dxf-to-geopackage-with-layer-and-field-mapping) | [Deutsch](#deutsch)

**DXF-zu-GIS** is a QGIS plugin (Python / PyQGIS), published in the [official QGIS Plugin Repository](https://plugins.qgis.org/plugins/dxf_zu_gis/), that converts **CAD drawings (DXF)** – for example a survey plan from a surveying office – into a **GeoPackage**. For each DXF layer you choose a **target layer**, decide whether **closed polylines become polygons**, choose which **DXF fields** are kept and set the **coordinate system**. The result is one GeoPackage layer per target layer and geometry type, plus a **protocol table** – ready for QGIS, ArcGIS or a database.

![DXF-zu-GIS test result: 46 DXF features in 10 DXF layers converted into 8 target layers](images/00_testergebnis_vorschau.png)

---

## Functions

| Function | What it does |
|---|---|
| **Read DXF** | Lists all DXF layers with the number of features and their geometry (point, line, polygon) |
| **Layer mapping** | DXF layer → target layer; empty = not converted (e.g. `0`, `DEFPOINTS`); several DXF layers can go into one target layer (e.g. `BORD` and `BORD_NEU` → `bordstein`) |
| **Lines to polygons** | Closed polylines of a DXF layer become polygons (tolerance in metres); open lines stay lines and are reported |
| **Field mapping** | DXF fields (layer, handle, text, line type, …) can be kept and renamed; the height (Z) of points can be saved in the field `hoehe` |
| **Coordinate system** | DXF files have no coordinate system – it is set when converting (default EPSG:25832) |
| **GeoPackage output** | One layer per target layer and geometry type (`_punkte`, `_linien`, `_flaechen` only when needed) and the table `dxf_protokoll` (DXF layer, features, target layer, status) |

**Mapping as CSV:** the layer mapping can be saved as CSV (`dxf_layer;ziellayer;flaeche`) and loaded again – useful when an office always uses the same CAD layers.

**Names:** target layer and field names are cleaned automatically for the GeoPackage (lower case, umlauts replaced, e.g. `Gebäude` → `gebaeude`).

**Settings and language:** file paths, coordinate system and options are remembered. The interface is shown in German when QGIS runs in German, otherwise in English.

**Export:** the GeoPackage is written with the QGIS file writer; the layers are loaded into the project in a group and a double click in the result table zooms to a layer.

## Test result

The repository contains a fictitious survey plan of a street in Essen (`testdata/lageplan_test.dxf`, EPSG:25832, 46 features in 10 DXF layers) and the mapping `testdata/zuordnung_vermessung.csv`. One built-in problem: one building line has a **gap of 0.30 m** and is not closed. Result in QGIS 3.34:

| Output layer | Geometry | Features |
|---|---|---|
| bordstein (from `BORD` + `BORD_NEU`) | Line | 5 |
| gebaeude_flaechen | Polygon | 3 |
| gebaeude_linien (open building line) | Line | 1 |
| zaun | Line | 2 |
| schacht | Point | 4 |
| baum | Point | 6 |
| hoehenpunkte (with field `hoehe`) | Point | 12 |
| beschriftung (point numbers, field `text`) | Point | 8 |

**41 features converted into 8 target layers, 5 skipped** (`0`, `DEFPOINTS`). The plugin reports: *1 open line in polygon layer 'GEB' – kept as line*. The result file is included as `testdata/lageplan_test.gpkg`. The logic is also checked with 5 automatic tests (`tests/test_core.py`, pytest).

![Layer mapping and result](images/01_dialog_layer_mapping.png)

![Field mapping](images/02_dialog_field_mapping.png)

![DXF-zu-GIS with English interface](images/03_english_interface.png)

---

## Installation

**From the QGIS Plugin Repository (recommended):** QGIS → **Plugins → Manage and Install Plugins → All** → search for **DXF-zu-GIS** → **Install Plugin**

**From ZIP:**
1. Download this repository as ZIP (**Code → Download ZIP**) and unpack it
2. Zip only the folder `dxf_zu_gis` (so that the ZIP contains `dxf_zu_gis/…`)
3. QGIS → **Plugins → Manage and Install Plugins → Install from ZIP** → select the ZIP

A DXF-zu-GIS icon appears in the toolbar and under **Vector → DXF-zu-GIS**.

Requirements: QGIS 3.28 or newer (prepared for QGIS 4 / Qt6).

## Usage

1. Open DXF-zu-GIS and choose the DXF file (or `testdata/lageplan_test.dxf`)
2. Click **DXF lesen** (read DXF) – all DXF layers are listed
3. Enter a target layer for each DXF layer (empty = skip) and tick **Als Fläche** (as polygon) where closed lines should become polygons – or click **Zuordnung laden…** and choose `testdata/zuordnung_vermessung.csv`
4. Optional: tab **Feldzuordnung** – choose and rename the DXF fields
5. Choose the coordinate system of the DXF (default EPSG:25832) and the output GeoPackage
6. Click **Umwandeln** (convert) – the layers are loaded into the project

---

## Technical details

- **PyQGIS**: reads the DXF with the GDAL/OGR DXF driver (`QgsVectorLayer`), builds memory layers and writes them with `QgsVectorFileWriter.writeAsVectorFormatV3`
- **Logic**: own Python module (`core.py`) without extra libraries – name cleaning, mapping CSV, geometry class, closed-line check, output plan with layer names and warnings
- **Geometry**: closed polylines → polygons with the exterior ring (Z kept if wanted), multi-parts with one part → single parts, Z/M handling
- **User interface**: Qt dialog written in Python (tabs for layer and field mapping, QgsProjectionSelectionWidget, editable tables with check boxes)
- **Protocol**: table `dxf_protokoll` without geometry in the same GeoPackage
- **Settings**: QgsSettings; **translation**: German/English depending on the QGIS locale (also the messages from `core.py`)
- Compatible with QGIS 3.x and 4.x

## Roadmap

- Blocks (INSERT) as points with block name and attributes
- Processing algorithm for batch conversion of many DXF files

---

## Repository structure

```
QGIS-DXF-to-GIS/
├── dxf_zu_gis/
│   ├── __init__.py      # plugin entry point
│   ├── dxf_zu_gis.py    # main class: menu, toolbar, read DXF, convert, GeoPackage, protocol
│   ├── core.py          # logic in pure Python (testable without QGIS)
│   ├── dialog.py        # user interface
│   ├── i18n.py          # German / English texts
│   ├── metadata.txt     # plugin metadata
│   ├── icon.png
│   └── LICENSE
├── testdata/
│   ├── lageplan_test.dxf          # fictitious survey plan, 46 features, 10 DXF layers
│   ├── zuordnung_vermessung.csv   # layer mapping
│   └── lageplan_test.gpkg         # result of the test
├── tests/
│   └── test_core.py     # pytest tests of core.py
├── images/
│   ├── 00_testergebnis_vorschau.png
│   ├── 01_dialog_layer_mapping.png
│   ├── 02_dialog_field_mapping.png
│   └── 03_english_interface.png
├── LICENSE
└── README.md
```

## Tools

QGIS 3.44 · Python · PyQGIS · Qt (PyQt) · GDAL/OGR · GeoPackage

## License

MIT License – see [LICENSE](LICENSE)

---
---

# Deutsch

[English](#qgis-dxf-zu-gis--cad-dxf-to-geopackage-with-layer-and-field-mapping) | [Deutsch](#deutsch)

**DXF-zu-GIS** ist ein QGIS-Plugin (Python / PyQGIS), veröffentlicht im [offiziellen QGIS-Plugin-Repository](https://plugins.qgis.org/plugins/dxf_zu_gis/), das **CAD-Zeichnungen (DXF)** – zum Beispiel einen Lageplan aus dem Vermessungsbüro – in ein **GeoPackage** umwandelt. Für jeden DXF-Layer wird ein **Ziellayer** gewählt, festgelegt, ob **geschlossene Polylinien Flächen werden**, welche **DXF-Felder** übernommen werden und welches **Koordinatensystem** gilt. Ergebnis ist ein GeoPackage-Layer je Ziellayer und Geometrietyp sowie eine **Protokolltabelle** – direkt nutzbar in QGIS, ArcGIS oder einer Datenbank.

![DXF-zu-GIS Testergebnis: 46 DXF-Objekte in 10 DXF-Layern in 8 Ziellayer umgewandelt](images/00_testergebnis_vorschau.png)

---

## Funktionen

| Funktion | Was sie macht |
|---|---|
| **DXF lesen** | Listet alle DXF-Layer mit Anzahl der Objekte und Geometrie (Punkt, Linie, Fläche) |
| **Layer-Zuordnung** | DXF-Layer → Ziellayer; leer = nicht übernehmen (z. B. `0`, `DEFPOINTS`); mehrere DXF-Layer können in einen Ziellayer gehen (z. B. `BORD` und `BORD_NEU` → `bordstein`) |
| **Linien zu Flächen** | Geschlossene Polylinien eines DXF-Layers werden Flächen (Toleranz in Metern); offene Linien bleiben Linien und werden gemeldet |
| **Feldzuordnung** | DXF-Felder (Layer, Handle, Text, Linientyp, …) übernehmen und umbenennen; Höhe (Z) von Punkten im Feld `hoehe` |
| **Koordinatensystem** | DXF-Dateien haben kein Koordinatensystem – es wird beim Umwandeln gesetzt (Standard EPSG:25832) |
| **Ausgabe GeoPackage** | Ein Layer je Ziellayer und Geometrietyp (`_punkte`, `_linien`, `_flaechen` nur wenn nötig) und die Tabelle `dxf_protokoll` (DXF-Layer, Objekte, Ziellayer, Status) |

**Zuordnung als CSV:** die Layer-Zuordnung kann als CSV (`dxf_layer;ziellayer;flaeche`) gespeichert und wieder geladen werden – praktisch, wenn ein Büro immer dieselben CAD-Layer verwendet.

**Namen:** Namen von Ziellayern und Feldern werden für das GeoPackage automatisch bereinigt (klein, Umlaute ersetzt, z. B. `Gebäude` → `gebaeude`).

**Einstellungen und Sprache:** Dateipfade, Koordinatensystem und Optionen bleiben gespeichert. Die Oberfläche ist Deutsch, wenn QGIS auf Deutsch läuft, sonst Englisch.

**Export:** das GeoPackage wird mit dem QGIS-Dateischreiber erzeugt; die Layer werden als Gruppe in das Projekt geladen, ein Doppelklick in der Ergebnistabelle zoomt zum Layer.

## Testergebnis

Das Repository enthält einen fiktiven Lageplan einer Straße in Essen (`testdata/lageplan_test.dxf`, EPSG:25832, 46 Objekte in 10 DXF-Layern) und die Zuordnung `testdata/zuordnung_vermessung.csv`. Eingebautes Problem: eine Gebäudelinie hat eine **Lücke von 0,30 m** und ist nicht geschlossen. Ergebnis in QGIS 3.34:

| Ausgabelayer | Geometrie | Objekte |
|---|---|---|
| bordstein (aus `BORD` + `BORD_NEU`) | Linie | 5 |
| gebaeude_flaechen | Fläche | 3 |
| gebaeude_linien (offene Gebäudelinie) | Linie | 1 |
| zaun | Linie | 2 |
| schacht | Punkt | 4 |
| baum | Punkt | 6 |
| hoehenpunkte (mit Feld `hoehe`) | Punkt | 12 |
| beschriftung (Punktnummern, Feld `text`) | Punkt | 8 |

**41 Objekte in 8 Ziellayer übernommen, 5 übersprungen** (`0`, `DEFPOINTS`). Das Plugin meldet: *1 offene Linie im Flächen-Layer 'GEB' – als Linie übernommen*. Die Ergebnisdatei liegt als `testdata/lageplan_test.gpkg` bei. Die Logik wird zusätzlich mit 5 automatischen Tests geprüft (`tests/test_core.py`, pytest).

![Layer-Zuordnung und Ergebnis](images/01_dialog_layer_mapping.png)

![Feldzuordnung](images/02_dialog_field_mapping.png)

![DXF-zu-GIS mit englischer Oberfläche](images/03_english_interface.png)

---

## Installation

**Aus dem QGIS-Plugin-Repository (empfohlen):** QGIS → **Erweiterungen → Erweiterungen verwalten und installieren → Alle** → nach **DXF-zu-GIS** suchen → **Erweiterung installieren**

**Aus ZIP:**
1. Dieses Repository als ZIP herunterladen (**Code → Download ZIP**) und entpacken
2. Nur den Ordner `dxf_zu_gis` zippen (so dass das ZIP `dxf_zu_gis/…` enthält)
3. QGIS → **Erweiterungen → Erweiterungen verwalten und installieren → Aus ZIP installieren** → ZIP wählen

In der Werkzeugleiste und unter **Vektor → DXF-zu-GIS** erscheint das Symbol von DXF-zu-GIS.

Voraussetzungen: QGIS 3.28 oder neuer (vorbereitet für QGIS 4 / Qt6).

## Bedienung

1. DXF-zu-GIS öffnen und die DXF-Datei wählen (oder `testdata/lageplan_test.dxf`)
2. **DXF lesen** klicken – alle DXF-Layer werden aufgelistet
3. Für jeden DXF-Layer einen Ziellayer eintragen (leer = überspringen) und **Als Fläche** anhaken, wo geschlossene Linien Flächen werden sollen – oder **Zuordnung laden…** und `testdata/zuordnung_vermessung.csv` wählen
4. Optional: Reiter **Feldzuordnung** – DXF-Felder wählen und umbenennen
5. Koordinatensystem der DXF (Standard EPSG:25832) und Ausgabe-GeoPackage wählen
6. **Umwandeln** klicken – die Layer werden in das Projekt geladen

---

## Technische Details

- **PyQGIS**: liest die DXF mit dem GDAL/OGR-DXF-Treiber (`QgsVectorLayer`), erzeugt Memory-Layer und schreibt sie mit `QgsVectorFileWriter.writeAsVectorFormatV3`
- **Logik**: eigenes Python-Modul (`core.py`) ohne Zusatzbibliotheken – Namensbereinigung, Zuordnungs-CSV, Geometrieklasse, Prüfung geschlossener Linien, Ausgabeplan mit Layernamen und Hinweisen
- **Geometrie**: geschlossene Polylinien → Flächen mit Außenring (Z auf Wunsch erhalten), Multi-Geometrien mit einem Teil → einfache Geometrien, Umgang mit Z/M
- **Oberfläche**: Qt-Dialog in Python (Reiter für Layer- und Feldzuordnung, QgsProjectionSelectionWidget, bearbeitbare Tabellen mit Kontrollkästchen)
- **Protokoll**: Tabelle `dxf_protokoll` ohne Geometrie im selben GeoPackage
- **Einstellungen**: QgsSettings; **Übersetzung**: Deutsch/Englisch je nach QGIS-Sprache (auch die Meldungen aus `core.py`)
- Kompatibel mit QGIS 3.x und 4.x

## Roadmap

- Blöcke (INSERT) als Punkte mit Blockname und Attributen
- Processing-Algorithmus für die Stapelumwandlung vieler DXF-Dateien

## Werkzeuge

QGIS 3.44 · Python · PyQGIS · Qt (PyQt) · GDAL/OGR · GeoPackage

## Lizenz

MIT-Lizenz – siehe [LICENSE](LICENSE)
