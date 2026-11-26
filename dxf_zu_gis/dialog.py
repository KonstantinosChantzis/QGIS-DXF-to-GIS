"""Dialogfenster von DXF-zu-GIS (ohne .ui-Datei)."""

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QCheckBox,
    QPushButton,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
    QFileDialog,
    QTabWidget,
    QWidget,
)
from qgis.gui import QgsProjectionSelectionWidget, QgsDoubleSpinBox
from qgis.core import QgsSettings, QgsCoordinateReferenceSystem

from . import core
from .i18n import tr

KEY = "dxf_zu_gis/"
EDIT = QAbstractItemView.EditTrigger
try:
    CHECKED, UNCHECKED = Qt.CheckState.Checked, Qt.CheckState.Unchecked
    USER_CHECKABLE = Qt.ItemFlag.ItemIsUserCheckable
    EDITABLE = Qt.ItemFlag.ItemIsEditable
except AttributeError:
    CHECKED, UNCHECKED = Qt.Checked, Qt.Unchecked
    USER_CHECKABLE = Qt.ItemIsUserCheckable
    EDITABLE = Qt.ItemIsEditable


def _check_item(state):
    item = QTableWidgetItem("")
    item.setFlags((item.flags() | USER_CHECKABLE) & ~EDITABLE)
    item.setCheckState(CHECKED if state else UNCHECKED)
    return item


def _ro_item(text):
    item = QTableWidgetItem(str(text))
    item.setFlags(item.flags() & ~EDITABLE)
    return item


class DxfDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("DXF-zu-GIS – DXF nach GeoPackage mit Layer- und Feldzuordnung"))
        self.resize(860, 860)
        layout = QVBoxLayout(self)

        form = QFormLayout()
        row = QHBoxLayout()
        self.dxf_path = QLineEdit()
        browse = QPushButton(tr("Durchsuchen…"))
        browse.clicked.connect(self.choose_dxf)
        self.read_button = QPushButton(tr("DXF lesen"))
        row.addWidget(self.dxf_path)
        row.addWidget(browse)
        row.addWidget(self.read_button)
        form.addRow(tr("DXF-Datei:"), row)
        layout.addLayout(form)

        tabs = QTabWidget()
        # --- Reiter Layer-Zuordnung ---
        w1 = QWidget()
        v1 = QVBoxLayout(w1)
        v1.addWidget(QLabel(tr("Ziellayer leer lassen = DXF-Layer wird nicht übernommen. "
                               "Mehrere DXF-Layer können in denselben Ziellayer gehen.")))
        self.map_table = QTableWidget(0, 5)
        self.map_table.setHorizontalHeaderLabels(
            [tr("DXF-Layer"), tr("Objekte"), tr("Geometrie"), tr("Ziellayer"), tr("Als Fläche")])
        self.map_table.horizontalHeader().setStretchLastSection(True)
        self.map_table.setMinimumHeight(250)
        self.map_table.setEditTriggers(EDIT.DoubleClicked | EDIT.EditKeyPressed | EDIT.AnyKeyPressed)
        v1.addWidget(self.map_table)
        mrow = QHBoxLayout()
        self.load_map_button = QPushButton(tr("Zuordnung laden…"))
        self.save_map_button = QPushButton(tr("Zuordnung speichern…"))
        mrow.addStretch()
        mrow.addWidget(self.load_map_button)
        mrow.addWidget(self.save_map_button)
        v1.addLayout(mrow)
        tabs.addTab(w1, tr("Layer-Zuordnung"))

        # --- Reiter Feldzuordnung ---
        w2 = QWidget()
        v2 = QVBoxLayout(w2)
        self.field_table = QTableWidget(len(core.DXF_FIELDS), 3)
        self.field_table.setHorizontalHeaderLabels([tr("DXF-Feld"), tr("Zielfeld"), tr("Übernehmen")])
        self.field_table.setEditTriggers(EDIT.DoubleClicked | EDIT.EditKeyPressed | EDIT.AnyKeyPressed)
        for r, (src, target, keep) in enumerate(core.DXF_FIELDS):
            self.field_table.setItem(r, 0, _ro_item(src))
            self.field_table.setItem(r, 1, QTableWidgetItem(target))
            self.field_table.setItem(r, 2, _check_item(keep))
        self.field_table.resizeColumnsToContents()
        v2.addWidget(self.field_table)
        self.chk_zfield = QCheckBox(tr("Höhe (Z) bei Punkten als Feld 'hoehe' speichern"))
        self.chk_zfield.setChecked(True)
        v2.addWidget(self.chk_zfield)
        tabs.addTab(w2, tr("Feldzuordnung"))
        layout.addWidget(tabs)

        # --- Optionen und Ausgabe ---
        box = QGroupBox(tr("Optionen und Ausgabe"))
        f2 = QFormLayout(box)
        self.crs = QgsProjectionSelectionWidget()
        self.crs.setCrs(QgsCoordinateReferenceSystem("EPSG:25832"))
        f2.addRow(tr("Koordinatensystem der DXF:"), self.crs)
        self.tol = QgsDoubleSpinBox()
        self.tol.setDecimals(3)
        self.tol.setRange(0.0, 10.0)
        self.tol.setValue(0.001)
        self.tol.setSuffix(" m")
        f2.addRow(tr("Toleranz geschlossene Linie:"), self.tol)
        self.chk_keepz = QCheckBox(tr("Z-Werte in der Geometrie behalten (3D)"))
        f2.addRow(self.chk_keepz)
        self.chk_load = QCheckBox(tr("Ergebnis in das Projekt laden"))
        self.chk_load.setChecked(True)
        f2.addRow(self.chk_load)
        orow = QHBoxLayout()
        self.out_path = QLineEdit()
        obrowse = QPushButton(tr("Durchsuchen…"))
        obrowse.clicked.connect(self.choose_out)
        orow.addWidget(self.out_path)
        orow.addWidget(obrowse)
        f2.addRow(tr("Ausgabe GeoPackage:"), orow)
        layout.addWidget(box)

        buttons = QHBoxLayout()
        self.run_button = QPushButton(tr("Umwandeln"))
        close_button = QPushButton(tr("Schließen"))
        close_button.clicked.connect(self.close)
        buttons.addStretch()
        buttons.addWidget(self.run_button)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)

        self.summary = QLabel("")
        self.summary.setWordWrap(True)
        self.summary.setMinimumHeight(44)
        layout.addWidget(self.summary)
        self.result_table = QTableWidget(0, 3)
        self.result_table.setHorizontalHeaderLabels([tr("Ausgabelayer"), tr("Geometrie"), tr("Objekte")])
        self.result_table.horizontalHeader().setStretchLastSection(True)
        self.result_table.setEditTriggers(EDIT.NoEditTriggers)
        self.result_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.result_table.setMinimumHeight(150)
        layout.addWidget(self.result_table)
        layout.addWidget(QLabel(tr("Doppelklick auf eine Zeile zoomt zum Layer.")))
        self.load_settings()

    # --- Dateiauswahl ---
    def choose_dxf(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("DXF-Datei öffnen"), self.dxf_path.text(), "DXF (*.dxf)")
        if path:
            self.dxf_path.setText(path)
            if not self.out_path.text().strip():
                self.out_path.setText(path[:-4] + ".gpkg")

    def choose_out(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("GeoPackage speichern"), self.out_path.text(),
                                              "GeoPackage (*.gpkg)")
        if path:
            if not path.lower().endswith(".gpkg"):
                path += ".gpkg"
            self.out_path.setText(path)

    # --- Tabellen ---
    def fill_layers(self, stats, mapping):
        """stats: {dxf_layer: Counter(klasse -> anzahl)}; mapping: Vorschlag/gespeicherte Zuordnung."""
        names = {core.POINT: tr("Punkt"), core.LINE: tr("Linie"), core.POLYGON: tr("Fläche"), None: tr("ohne")}
        self.map_table.setRowCount(len(stats))
        for r, (src, cnt) in enumerate(stats.items()):
            target, poly = mapping.get(src, (core.default_target(src), False))
            geo = ", ".join(f"{n} {names[k]}" for k, n in sorted(cnt.items(), key=lambda kv: str(kv[0])))
            self.map_table.setItem(r, 0, _ro_item(src))
            self.map_table.setItem(r, 1, _ro_item(sum(cnt.values())))
            self.map_table.setItem(r, 2, _ro_item(geo))
            self.map_table.setItem(r, 3, QTableWidgetItem(target))
            self.map_table.setItem(r, 4, _check_item(poly))
        self.map_table.resizeColumnsToContents()

    def mapping(self):
        result = {}
        for r in range(self.map_table.rowCount()):
            src = self.map_table.item(r, 0).text()
            target = core.clean_name(self.map_table.item(r, 3).text())
            poly = self.map_table.item(r, 4).checkState() == CHECKED
            result[src] = (target, poly)
        return result

    def apply_mapping(self, mapping):
        for r in range(self.map_table.rowCount()):
            src = self.map_table.item(r, 0).text()
            if src in mapping:
                target, poly = mapping[src]
                self.map_table.item(r, 3).setText(target)
                self.map_table.item(r, 4).setCheckState(CHECKED if poly else UNCHECKED)
        self.map_table.resizeColumnsToContents()

    def field_map(self):
        rows = []
        for r in range(self.field_table.rowCount()):
            rows.append((self.field_table.item(r, 0).text(),
                         core.clean_name(self.field_table.item(r, 1).text()),
                         self.field_table.item(r, 2).checkState() == CHECKED))
        return rows

    def show_result(self, counts):
        names = {core.POINT: tr("Punkt"), core.LINE: tr("Linie"), core.POLYGON: tr("Fläche")}
        self.result_table.setRowCount(len(counts))
        for r, (out, (cls, n)) in enumerate(counts.items()):
            for c, val in enumerate((out, names[cls], str(n))):
                self.result_table.setItem(r, c, QTableWidgetItem(val))
        self.result_table.resizeColumnsToContents()

    # --- Einstellungen ---
    def load_settings(self):
        s = QgsSettings()
        self.dxf_path.setText(s.value(KEY + "dxf", "", type=str))
        self.out_path.setText(s.value(KEY + "out", "", type=str))
        self.tol.setValue(s.value(KEY + "tol", self.tol.value(), type=float))
        self.chk_keepz.setChecked(s.value(KEY + "keepz", False, type=bool))
        self.chk_zfield.setChecked(s.value(KEY + "zfield", True, type=bool))
        self.chk_load.setChecked(s.value(KEY + "load", True, type=bool))
        authid = s.value(KEY + "crs", "EPSG:25832", type=str)
        self.crs.setCrs(QgsCoordinateReferenceSystem(authid))

    def save_settings(self):
        s = QgsSettings()
        s.setValue(KEY + "dxf", self.dxf_path.text())
        s.setValue(KEY + "out", self.out_path.text())
        s.setValue(KEY + "tol", self.tol.value())
        s.setValue(KEY + "keepz", self.chk_keepz.isChecked())
        s.setValue(KEY + "zfield", self.chk_zfield.isChecked())
        s.setValue(KEY + "load", self.chk_load.isChecked())
        s.setValue(KEY + "crs", self.crs.crs().authid())
