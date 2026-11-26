"""Hauptklasse: Menüeintrag, Werkzeugleisten-Knopf, DXF lesen, Umwandlung
in ein GeoPackage (ein Layer je Ziellayer und Geometrie), Protokoll."""

import os
from collections import Counter, OrderedDict

from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction, QFileDialog
from qgis.PyQt.QtCore import QVariant
from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsFeature,
    QgsField,
    QgsFields,
    QgsGeometry,
    QgsPolygon,
    QgsVectorFileWriter,
    QgsWkbTypes,
    QgsCoordinateTransform,
    QgsRectangle,
)

from . import core
from .dialog import DxfDialog
from .i18n import tr, is_german

WRITER_OK = QgsVectorFileWriter.WriterError.NoError
NEW_FILE = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteFile
NEW_LAYER = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
try:
    from qgis.core import Qgis

    NO_GEOMETRY = Qgis.WkbType.NoGeometry
except AttributeError:
    NO_GEOMETRY = QgsWkbTypes.Type.NoGeometry

URI_TYPE = {core.POINT: "Point", core.LINE: "LineString", core.POLYGON: "Polygon"}
OWN = "dxf_zu_gis/output"


class DxfZuGisPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dialog = None
        self.records = []
        self.records_path = ""
        self.out_layers = {}

    def initGui(self):
        icon = QIcon(os.path.join(os.path.dirname(__file__), "icon.png"))
        self.action = QAction(icon, "DXF-zu-GIS", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToVectorMenu("&DXF-zu-GIS", self.action)

    def unload(self):
        self.iface.removeToolBarIcon(self.action)
        self.iface.removePluginVectorMenu("&DXF-zu-GIS", self.action)

    def run(self):
        if self.dialog is None:
            self.dialog = DxfDialog(self.iface.mainWindow())
            self.dialog.read_button.clicked.connect(self.read_dxf)
            self.dialog.run_button.clicked.connect(self.convert)
            self.dialog.load_map_button.clicked.connect(self.load_mapping)
            self.dialog.save_map_button.clicked.connect(self.save_mapping)
            self.dialog.result_table.cellDoubleClicked.connect(self.zoom_to)
        self.dialog.show()
        self.dialog.raise_()

    # --- DXF lesen ---
    def read_dxf(self):
        d = self.dialog
        path = d.dxf_path.text().strip()
        if not path or not os.path.isfile(path):
            d.summary.setText(tr("Bitte eine vorhandene DXF-Datei auswählen."))
            return False
        src = QgsVectorLayer(f"{path}|layername=entities", "dxf", "ogr")
        if not src.isValid():
            d.summary.setText(tr("Die DXF-Datei konnte nicht gelesen werden: {path}", path=path))
            return False
        names = src.fields().names()
        tol = d.tol.value()
        self.records = []
        self.records_path = path
        stats = OrderedDict()
        for f in src.getFeatures():
            g = QgsGeometry(f.geometry())
            gcl, closed = None, False
            if g is not None and not g.isEmpty():
                gcl = core.geom_class(QgsWkbTypes.displayString(g.wkbType()))
                closed = self._closed(g, gcl, tol)
            layer_name = str(f["Layer"]) if "Layer" in names and f["Layer"] is not None else "0"
            attrs = {n: f[n] for n in names}
            self.records.append({"layer": layer_name, "cls": gcl, "closed": closed, "geom": g, "attrs": attrs})
            stats.setdefault(layer_name, Counter())[gcl] += 1
        stats = OrderedDict(sorted(stats.items(), key=lambda kv: kv[0].upper()))
        d.fill_layers(stats, {})
        d.summary.setText(tr("{n} Objekte in {k} DXF-Layern gelesen.", n=len(self.records), k=len(stats)))
        d.save_settings()
        return True

    @staticmethod
    def _closed(g, gcl, tol):
        if gcl != core.LINE:
            return False
        line = g.asMultiPolyline()[0] if g.isMultipart() else g.asPolyline()
        return core.is_closed([(p.x(), p.y()) for p in line], tol)

    # --- Zuordnung laden / speichern ---
    def load_mapping(self):
        d = self.dialog
        path, _ = QFileDialog.getOpenFileName(d, tr("Zuordnung laden"), "", "CSV (*.csv *.txt)")
        if not path:
            return
        try:
            mapping = core.read_mapping(path)
        except (OSError, UnicodeDecodeError) as exc:
            d.summary.setText(tr("Zuordnung konnte nicht gelesen werden: {msg}", msg=str(exc)))
            return
        d.apply_mapping(mapping)
        d.summary.setText(tr("Zuordnung geladen: {n} DXF-Layer", n=len(mapping)))

    def save_mapping(self):
        d = self.dialog
        if d.map_table.rowCount() == 0:
            d.summary.setText(tr("Bitte zuerst die DXF-Datei lesen."))
            return
        path, _ = QFileDialog.getSaveFileName(d, tr("Zuordnung speichern"), "zuordnung.csv", "CSV (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        core.write_mapping(path, d.mapping())
        d.summary.setText(tr("Zuordnung gespeichert: {path}", path=path))

    # --- Umwandeln ---
    def _target_geometry(self, rec, ocl, keep_z):
        g = QgsGeometry(rec["geom"])
        if ocl == core.POLYGON and rec["cls"] == core.LINE:
            part = g.constGet()
            if g.isMultipart():
                part = part.geometryN(0)
            poly = QgsPolygon()
            poly.setExteriorRing(part.clone())
            g = QgsGeometry(poly)
        if g.isMultipart() and g.constGet().numGeometries() == 1:
            g = QgsGeometry(g.constGet().geometryN(0).clone())
        z = None
        if QgsWkbTypes.hasZ(g.wkbType()) and ocl == core.POINT:
            z = g.constGet().z()
        if keep_z and not QgsWkbTypes.hasZ(g.wkbType()):
            g.get().addZValue(0.0)
        if not keep_z and QgsWkbTypes.hasZ(g.wkbType()):
            g.get().dropZValue()
        if QgsWkbTypes.hasM(g.wkbType()):
            g.get().dropMValue()
        return g, z

    def convert(self):
        d = self.dialog
        if self.records_path != d.dxf_path.text().strip() or not self.records:
            if not self.read_dxf():
                return
        out = d.out_path.text().strip()
        if not out:
            d.summary.setText(tr("Bitte eine Ausgabedatei (GeoPackage) angeben."))
            return
        if not out.lower().endswith(".gpkg"):
            out += ".gpkg"
            d.out_path.setText(out)
        core.set_language("de" if is_german() else "en")
        field_map = [r for r in d.field_map() if r[2]]
        errors = core.check_fields(field_map)
        if errors:
            d.summary.setText(tr("Feldzuordnung prüfen: {msg}", msg="; ".join(errors)))
            return
        mapping = d.mapping()
        if not any(t for t, _p in mapping.values()):
            d.summary.setText(tr("Kein DXF-Layer hat einen Ziellayer."))
            return
        d.save_settings()
        keep_z, zfield = d.chk_keepz.isChecked(), d.chk_zfield.isChecked()
        crs = d.crs.crs()

        for r in self.records:
            r["closed"] = self._closed(r["geom"], r["cls"], d.tol.value())
        recs = [(r["layer"], r["cls"], r["closed"]) for r in self.records]
        assign, counts, skipped, warnings = core.plan(recs, mapping)

        self.remove_layers()
        first = True
        for name, (ocl, _n) in counts.items():
            uri = URI_TYPE[ocl] + ("Z" if keep_z else "") + f"?crs={crs.authid()}"
            vl = QgsVectorLayer(uri, name, "memory")
            flds = QgsFields()
            for _src, target, _keep in field_map:
                flds.append(QgsField(target, QVariant.String))
            if zfield and ocl == core.POINT:
                flds.append(QgsField("hoehe", QVariant.Double))
            vl.dataProvider().addAttributes(flds)
            vl.updateFields()
            feats = []
            for rec, a in zip(self.records, assign):
                if a != name:
                    continue
                g, z = self._target_geometry(rec, ocl, keep_z)
                f = QgsFeature(vl.fields())
                f.setGeometry(g)
                vals = []
                for src, _target, _keep in field_map:
                    v = rec["attrs"].get(src)
                    vals.append(None if v is None or str(v) in ("", "NULL") else str(v))
                if zfield and ocl == core.POINT:
                    vals.append(None if z is None else round(z, 3))
                f.setAttributes(vals)
                feats.append(f)
            vl.dataProvider().addFeatures(feats)
            if not self._write(vl, out, name, first):
                return
            first = False
        if not self._write_protocol(out, mapping, counts, skipped):
            return

        if d.chk_load.isChecked():
            self.load_result(out, counts)
        d.show_result(counts)
        text = core.summary(counts, skipped) + " → " + out
        if warnings:
            text += "\n" + tr("Hinweise:") + " " + " · ".join(warnings)
        d.summary.setText(text)

    def _write(self, vl, path, name, first, no_geometry=False):
        opts = QgsVectorFileWriter.SaveVectorOptions()
        opts.driverName = "GPKG"
        opts.fileEncoding = "UTF-8"
        opts.layerName = name
        opts.actionOnExistingFile = NEW_FILE if first else NEW_LAYER
        if no_geometry:
            opts.overrideGeometryType = NO_GEOMETRY
        res = QgsVectorFileWriter.writeAsVectorFormatV3(vl, path, QgsProject.instance().transformContext(), opts)
        if res[0] != WRITER_OK:
            self.dialog.summary.setText(tr("Export fehlgeschlagen: {msg}", msg=res[1]))
            return False
        return True

    def _write_protocol(self, path, mapping, counts, skipped):
        """Tabelle dxf_protokoll im GeoPackage: je DXF-Layer Anzahl, Ziel und Status."""
        vl = QgsVectorLayer("None", "dxf_protokoll", "memory")
        flds = QgsFields()
        for n, t in (("dxf_layer", QVariant.String), ("objekte", QVariant.Int),
                     ("ziellayer", QVariant.String), ("status", QVariant.String)):
            flds.append(QgsField(n, t))
        vl.dataProvider().addAttributes(flds)
        vl.updateFields()
        per_layer = Counter(r["layer"] for r in self.records)
        feats = []
        for src, n in sorted(per_layer.items(), key=lambda kv: kv[0].upper()):
            target = mapping.get(src, ("", False))[0]
            status = tr("übernommen") if target and skipped.get(src, 0) < n else tr("übersprungen")
            f = QgsFeature(vl.fields())
            f.setAttributes([src, n, target or None, status])
            feats.append(f)
        vl.dataProvider().addFeatures(feats)
        return self._write(vl, path, "dxf_protokoll", not counts, no_geometry=True)

    # --- Ergebnis laden, entfernen, zoomen ---
    def load_result(self, path, counts):
        root = QgsProject.instance().layerTreeRoot()
        group = root.insertGroup(0, "DXF – " + os.path.splitext(os.path.basename(path))[0])
        for name in counts:
            lyr = QgsVectorLayer(f"{path}|layername={name}", name, "ogr")
            if not lyr.isValid():
                continue
            lyr.setCustomProperty(OWN, True)
            QgsProject.instance().addMapLayer(lyr, False)
            group.addLayer(lyr)
            self.out_layers[name] = lyr.id()

    def remove_layers(self):
        prj = QgsProject.instance()
        for lid in self.out_layers.values():
            if prj.mapLayer(lid) is not None:
                prj.removeMapLayer(lid)
        self.out_layers = {}
        root = prj.layerTreeRoot()
        for grp in root.findGroups():
            if grp.name().startswith("DXF – ") and not grp.children():
                root.removeChildNode(grp)

    def zoom_to(self, row, _col):
        item = self.dialog.result_table.item(row, 0)
        if item is None:
            return
        layer = QgsProject.instance().mapLayer(self.out_layers.get(item.text(), ""))
        if layer is None:
            return
        canvas = self.iface.mapCanvas()
        ext = QgsRectangle(layer.extent())
        dest = canvas.mapSettings().destinationCrs()
        if layer.crs() != dest:
            ext = QgsCoordinateTransform(layer.crs(), dest, QgsProject.instance()).transformBoundingBox(ext)
        if not dest.isGeographic() and (ext.width() < 100 or ext.height() < 100):
            c = ext.center()
            half = max(50.0, ext.width() / 2, ext.height() / 2)
            ext = QgsRectangle(c.x() - half, c.y() - half, c.x() + half, c.y() + half)
        canvas.setExtent(ext)
        canvas.refresh()
