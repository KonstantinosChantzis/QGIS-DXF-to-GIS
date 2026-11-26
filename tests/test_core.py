"""Tests der reinen Python-Logik (ohne QGIS): pytest tests/"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("core", ROOT / "dxf_zu_gis" / "core.py")
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)


def test_clean_name():
    assert core.clean_name("Gebäude Bestand") == "gebaeude_bestand"
    assert core.clean_name("  BORD-NEU ") == "bord_neu"
    assert core.clean_name("3D Punkte") == "l_3d_punkte"
    assert core.default_target("DEFPOINTS") == ""
    assert core.default_target("0") == ""


def test_geom_class_and_closed():
    assert core.geom_class("LineStringZ") == core.LINE
    assert core.geom_class("MultiPoint") == core.POINT
    assert core.geom_class("Polygon") == core.POLYGON
    assert core.geom_class("NoGeometry") is None
    sq = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
    assert core.is_closed(sq)
    assert not core.is_closed([(0, 0), (10, 0), (10, 10), (0, 10), (0, 0.3)])
    assert core.polygon_area(sq[:-1]) == 100


def test_mapping_roundtrip(tmp_path):
    m = {"GEB": ("gebaeude", True), "0": ("", False)}
    p = tmp_path / "z.csv"
    core.write_mapping(p, m)
    assert core.read_mapping(p) == m
    assert len(core.read_mapping(ROOT / "testdata" / "zuordnung_vermessung.csv")) == 10


def test_check_fields():
    core.set_language("de")
    assert core.check_fields([("Layer", "dxf_layer", True), ("Text", "text", True)]) == []
    errs = core.check_fields([("Layer", "name", True), ("Text", "name", True), ("Linetype", "fid", True)])
    assert len(errs) == 2


def test_plan_testdata_case():
    """Gleicher Fall wie testdata/lageplan_test.dxf mit zuordnung_vermessung.csv."""
    L, P = core.LINE, core.POINT
    rec = ([("0", L, False)] * 2 + [("BAUM", P, False)] * 6 + [("BORD", L, False)] * 4
           + [("BORD_NEU", L, False)] + [("DEFPOINTS", P, False)] * 3
           + [("GEB", L, True)] * 3 + [("GEB", L, False)] + [("HP", P, False)] * 12
           + [("SCHACHT", P, False)] * 4 + [("TEXT_PNR", P, False)] * 8 + [("ZAUN", L, False)] * 2)
    mapping = core.read_mapping(ROOT / "testdata" / "zuordnung_vermessung.csv")
    assign, counts, skipped, warnings = core.plan(rec, mapping)
    assert len(assign) == 46
    assert {k: v[1] for k, v in counts.items()} == {
        "baum": 6, "bordstein": 5, "gebaeude_flaechen": 3, "gebaeude_linien": 1,
        "hoehenpunkte": 12, "schacht": 4, "beschriftung": 8, "zaun": 2}
    assert sum(skipped.values()) == 5
    assert len(warnings) == 1 and "GEB" in warnings[0]
    core.set_language("en")
    assert core.summary(counts, skipped).startswith("41 feature(s) converted into 8")
    core.set_language("de")
