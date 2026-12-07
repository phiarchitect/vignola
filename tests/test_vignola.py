"""Unit and compliance tests for ``phiarchitect.vignola`` codex and 2D/3D models."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

from phiarchitect.vignola.assemble import assemble_edition
from phiarchitect.vignola.models import (
    IONIC_VOLUTE_CENTERS,
    VIGNOLA_ORDERS,
    build_order_mesh_3d,
    entasis_profile,
    export_freecad_profile_spec,
    export_ingetrazo_scene_spec,
    export_obj,
    ionic_volute_arcs,
    render_ionic_volute_svg,
    render_vignola_entasis_svg,
    verify_watertight,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_vignola_exact_modular_proportions() -> None:
    """Verify exact 1562 copperplate modular heights across all five classical orders."""
    assert VIGNOLA_ORDERS["tuscan"].column_m == Fraction(14, 1)
    assert VIGNOLA_ORDERS["tuscan"].entablature_m == Fraction(7, 2)
    assert VIGNOLA_ORDERS["tuscan"].total_m == Fraction(133, 6)

    assert VIGNOLA_ORDERS["doric"].column_m == Fraction(16, 1)
    assert VIGNOLA_ORDERS["doric"].entablature_m == Fraction(4, 1)
    assert VIGNOLA_ORDERS["doric"].total_m == Fraction(76, 3)

    assert VIGNOLA_ORDERS["ionic"].column_m == Fraction(18, 1)
    assert VIGNOLA_ORDERS["ionic"].entablature_m == Fraction(9, 2)
    assert VIGNOLA_ORDERS["ionic"].total_m == Fraction(57, 2)

    for slug in ("corinthian", "composite"):
        spec = VIGNOLA_ORDERS[slug]
        assert spec.column_m == Fraction(20, 1)
        assert spec.entablature_m == Fraction(5, 1)
        assert spec.pedestal_m == Fraction(7, 1)
        assert spec.total_m == Fraction(32, 1)


def test_entasis_and_volute_svgs_are_valid_euclid_graphics() -> None:
    """Verify Plate XXXI entasis and Plate XX volute SVGs are XML-valid with zero scripts."""
    pts = entasis_profile("corinthian", samples=12)
    assert pts[0][0] == Fraction(1, 1)
    assert pts[4][0] == Fraction(1, 1)
    assert pts[-1][0] == Fraction(5, 6)
    assert len(IONIC_VOLUTE_CENTERS) == 12
    assert len(ionic_volute_arcs()) == 12

    for svg_text in (render_vignola_entasis_svg("corinthian"), render_ionic_volute_svg()):
        assert "<script" not in svg_text.lower()
        root = ET.fromstring(svg_text)
        assert root.tag.endswith("svg")
        layers = {el.attrib.get("data-layer") for el in root.iter() if "data-layer" in el.attrib}
        assert {"graphics", "highlights", "elements", "points", "labels"}.issubset(layers)


def test_all_five_3d_orders_are_strictly_watertight() -> None:
    """Verify every Vignola 3D column/pedestal/entablature solid has unpaired == 0."""
    for slug in VIGNOLA_ORDERS:
        mesh = build_order_mesh_3d(slug, module_mm=Fraction(300, 1))
        unpaired, non_manifold = verify_watertight(mesh)
        assert unpaired == 0, f"{slug} mesh has {unpaired} unpaired edges"
        assert non_manifold == 0, f"{slug} mesh has {non_manifold} non-manifold edges"
        obj_text = export_obj(mesh)
        assert f"g {slug}_shaft" in obj_text
        igz = export_ingetrazo_scene_spec(slug)
        assert igz["mesh_metrics"]["watertight"] is True
        fc = export_freecad_profile_spec(slug)
        assert len(fc["revolve_shaft_rz_mm"]) == 13


def test_structure_map_100_percent_coverage_and_assembler_idempotent() -> None:
    """Verify all 76 BSB folios are mapped and ``assemble_edition`` is idempotent."""
    smap = json.loads(
        (REPO_ROOT / "resources" / "regola_1562" / "structure_map.json").read_text(encoding="utf-8")
    )
    assert len(smap["folios"]) == 76
    res = assemble_edition(REPO_ROOT, write=False)
    assert res["ok"] is True
    assert res["units_count"] == 31
    assert res["changed_count"] == 0
