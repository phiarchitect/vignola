"""Generate all Vignola 2D SVGs, 45 watertight 3D component OBJs, WebGL2 bundles, and 3D renders."""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from phiarchitect.vignola.models import (  # noqa: E402
    VIGNOLA_ORDERS,
    build_order_mesh_3d,
    export_component_obj,
    export_five_orders_webgl_scene,
    export_freecad_profile_spec,
    export_ingetrazo_scene_spec,
    export_mtl,
    export_obj,
    export_webgl_scene_json,
    render_all_3d_studio_plates,
    render_ionic_volute_svg,
    render_vignola_entasis_svg,
    verify_watertight,
)


def generate_study_assets(
    repo_root: Path | None = None, *, render_pngs: bool = True
) -> dict[str, object]:
    """Generate 2D SVGs, 45 component 3D OBJs, WebGL2 JSON bundles, and 3D studio PNG plates.

    Args:
        repo_root: Repository root directory (defaults to parent of ``demos/``).
        render_pngs: When True, render the 7 shaded 3D studio PNG plates (requires numpy & Pillow).

    Returns:
        Summary dictionary of generated files and watertight verification metrics.
    """
    root = repo_root or Path(__file__).resolve().parents[1]
    img_dir = root / "docsrc" / "_static" / "images"
    models_dir = root / "docsrc" / "_static" / "models"
    studies_dir = root / "docsrc" / "studies" / "assets"
    img_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)
    studies_dir.mkdir(parents=True, exist_ok=True)

    # 1. 2D exact-rational .euclid-graphic SVGs (all 5 entasis profiles + Plate XX volute)
    for slug in VIGNOLA_ORDERS:
        (img_dir / f"vignola_entasis_{slug}.svg").write_text(
            render_vignola_entasis_svg(slug), encoding="utf-8"
        )
    (img_dir / "vignola_ionic_volute.svg").write_text(
        render_ionic_volute_svg(), encoding="utf-8"
    )

    # 2. All 5 Orders x 9 Watertight 3D Components -> OBJ/MTL, WebGL2 JSON, IngeTrazo & FreeCAD
    metrics: dict[str, object] = {}
    for slug in VIGNOLA_ORDERS:
        mesh = build_order_mesh_3d(slug, module_mm=Fraction(300, 1))
        unpaired, non_manifold = verify_watertight(mesh)
        if unpaired != 0 or non_manifold != 0:
            raise AssertionError(f"Non-watertight order mesh {slug}: {(unpaired, non_manifold)}")

        # Full order OBJ + MTL in both _static/models/ (web download) and studies/assets/
        obj_text = export_obj(mesh)
        mtl_text = export_mtl(slug)
        (models_dir / f"vignola_{slug}.obj").write_text(obj_text, encoding="utf-8")
        (models_dir / f"vignola_{slug}.mtl").write_text(mtl_text, encoding="utf-8")
        (studies_dir / f"vignola_{slug}.obj").write_text(obj_text, encoding="utf-8")
        (studies_dir / f"vignola_{slug}.mtl").write_text(mtl_text, encoding="utf-8")

        # All 9 individual component OBJ files under _static/models/<order>/<component>.obj
        comp_dir = models_dir / slug
        comp_dir.mkdir(parents=True, exist_ok=True)
        for comp in mesh.components:
            cu, cn = verify_watertight(comp)
            if cu != 0 or cn != 0:
                raise AssertionError(f"Non-watertight component {slug}.{comp.name}: {(cu, cn)}")
            (comp_dir / f"{comp.name}.obj").write_text(
                export_component_obj(comp), encoding="utf-8"
            )

        # Compact single-order WebGL2 JSON scene
        wgl = export_webgl_scene_json(slug, module_mm=Fraction(300, 1))
        (models_dir / f"vignola_{slug}_webgl.json").write_text(
            json.dumps(wgl, separators=(",", ":")), encoding="utf-8"
        )

        # IngeTrazo IFC v2 & FreeCAD maker v2 descriptors
        igz = export_ingetrazo_scene_spec(slug, module_mm=Fraction(300, 1))
        fc = export_freecad_profile_spec(slug, module_mm=Fraction(300, 1))
        (studies_dir / f"vignola_{slug}_ingetrazo.json").write_text(
            json.dumps(igz, indent=2) + "\n", encoding="utf-8"
        )
        (studies_dir / f"vignola_{slug}_freecad.json").write_text(
            json.dumps(fc, indent=2) + "\n", encoding="utf-8"
        )
        metrics[slug] = igz["mesh_metrics"]

    # 3. Combined Five-Order 3D Lineup WebGL2 JSON scene
    five_wgl = export_five_orders_webgl_scene(module_mm=Fraction(300, 1))
    (models_dir / "vignola_five_orders_webgl.json").write_text(
        json.dumps(five_wgl, separators=(",", ":")), encoding="utf-8"
    )

    # 4. 7 High-resolution 3D studio PNG plates
    if render_pngs:
        rendered = render_all_3d_studio_plates(img_dir, module_mm=Fraction(300, 1))
        metrics["studio_renders"] = [p.name for p in rendered]

    return metrics


if __name__ == "__main__":
    summary = generate_study_assets()
    print(json.dumps(summary, indent=2))
