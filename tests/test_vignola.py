"""Unit and compliance tests for ``phiarchitect.vignola`` codex and 2D/3D component models."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

from phiarchitect.vignola.assemble import assemble_edition
from phiarchitect.vignola.models import (
    COMPONENT_ORDER,
    IONIC_VOLUTE_CENTERS,
    VIGNOLA_ORDERS,
    build_order_components_3d,
    build_order_mesh_3d,
    entasis_profile,
    export_component_obj,
    export_five_orders_webgl_scene,
    export_freecad_profile_spec,
    export_ingetrazo_scene_spec,
    export_mtl,
    export_obj,
    export_webgl_scene_json,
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
    """Verify Plate XXXI entasis (all 5 orders) and Plate XX volute SVGs are valid."""
    pts = entasis_profile("corinthian", samples=12)
    assert pts[0][0] == Fraction(1, 1)
    assert pts[4][0] == Fraction(1, 1)
    assert pts[-1][0] == Fraction(5, 6)
    assert len(IONIC_VOLUTE_CENTERS) == 12
    assert len(ionic_volute_arcs()) == 12

    svgs = [render_vignola_entasis_svg(slug) for slug in VIGNOLA_ORDERS]
    svgs.append(render_ionic_volute_svg())
    for svg_text in svgs:
        assert "<script" not in svg_text.lower()
        root = ET.fromstring(svg_text)
        assert root.tag.endswith("svg")
        layers = {el.attrib.get("data-layer") for el in root.iter() if "data-layer" in el.attrib}
        assert {"graphics", "highlights", "elements", "points", "labels"}.issubset(layers)


def test_all_45_individual_3d_components_and_five_orders_are_watertight() -> None:
    """Verify every one of the 45 classical 3D components and 5 orders has unpaired == 0."""
    assert len(COMPONENT_ORDER) == 9
    for slug, spec in VIGNOLA_ORDERS.items():
        comps = build_order_components_3d(slug, module_mm=Fraction(300, 1))
        assert tuple(c.name for c in comps) == COMPONENT_ORDER
        assert sum((c.height_m for c in comps), Fraction(0)) == spec.total_m
        assert comps[0].z_start_m == Fraction(0)
        assert comps[-1].z_end_m == spec.total_m

        for comp in comps:
            cu, cn = verify_watertight(comp)
            assert (cu, cn) == (0, 0), f"{slug}.{comp.name} not watertight: {(cu, cn)}"
            cobj = export_component_obj(comp)
            assert f"g {slug}_{comp.name}" in cobj

        mesh = build_order_mesh_3d(slug, module_mm=Fraction(300, 1))
        assert verify_watertight(mesh) == (0, 0)
        obj_text = export_obj(mesh)
        assert f"g {slug}_column_capital" in obj_text
        assert f"g {slug}_column_shaft" in obj_text
        assert "newmtl column_capital" in export_mtl(slug)

        igz = export_ingetrazo_scene_spec(slug)
        assert igz["mesh_metrics"]["watertight"] is True
        assert igz["mesh_metrics"]["components"] == 9
        assert len(igz["ifc_assemblies"]) == 9

        fc = export_freecad_profile_spec(slug)
        assert len(fc["revolve_shaft_rz_mm"]) == 17
        assert len(fc["component_elevations_mm"]) == 9

        wgl = export_webgl_scene_json(slug)
        assert len(wgl["components"]) == 9
        assert all(c["triangle_count"] > 0 for c in wgl["components"])

    five_wgl = export_five_orders_webgl_scene()
    assert len(five_wgl["components"]) == 45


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
