"""Generate Vignola 2D .euclid-graphic SVGs and watertight 3D IngeTrazo/FreeCAD specs."""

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
    export_freecad_profile_spec,
    export_ingetrazo_scene_spec,
    export_obj,
    render_ionic_volute_svg,
    render_vignola_entasis_svg,
    verify_watertight,
)


def generate_study_assets(repo_root: Path | None = None) -> dict[str, object]:
    """Generate 2D ``.euclid-graphic`` SVGs and 3D order manifests into ``docsrc/studies/``.

    Args:
        repo_root: Repository root directory (defaults to parent of ``demos/``).

    Returns:
        Summary dictionary of generated files and watertight verification metrics.
    """
    root = repo_root or Path(__file__).resolve().parents[1]
    img_dir = root / "docsrc" / "_static" / "images"
    studies_dir = root / "docsrc" / "studies" / "assets"
    img_dir.mkdir(parents=True, exist_ok=True)
    studies_dir.mkdir(parents=True, exist_ok=True)

    (img_dir / "vignola_entasis_corinthian.svg").write_text(
        render_vignola_entasis_svg("corinthian"), encoding="utf-8"
    )
    (img_dir / "vignola_ionic_volute.svg").write_text(
        render_ionic_volute_svg(), encoding="utf-8"
    )

    metrics: dict[str, object] = {}
    for slug in VIGNOLA_ORDERS:
        mesh = build_order_mesh_3d(slug, module_mm=Fraction(300, 1))
        unpaired, non_manifold = verify_watertight(mesh)
        if unpaired != 0 or non_manifold != 0:
            raise AssertionError(f"Non-watertight mesh for {slug}: {(unpaired, non_manifold)}")
        (studies_dir / f"vignola_{slug}.obj").write_text(export_obj(mesh), encoding="utf-8")
        igz = export_ingetrazo_scene_spec(slug, module_mm=Fraction(300, 1))
        fc = export_freecad_profile_spec(slug, module_mm=Fraction(300, 1))
        (studies_dir / f"vignola_{slug}_ingetrazo.json").write_text(
            json.dumps(igz, indent=2) + "\n", encoding="utf-8"
        )
        (studies_dir / f"vignola_{slug}_freecad.json").write_text(
            json.dumps(fc, indent=2) + "\n", encoding="utf-8"
        )
        metrics[slug] = igz["mesh_metrics"]
    return metrics


if __name__ == "__main__":
    summary = generate_study_assets()
    print(json.dumps(summary, indent=2))
