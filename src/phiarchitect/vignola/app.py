"""Command-line interface for Vignola's *Regola* (1562) codex and 2D/3D parametric models."""

from __future__ import annotations

import argparse
import json
from fractions import Fraction
from pathlib import Path
from typing import Any

from .models import (
    VIGNOLA_ORDERS,
    build_order_mesh_3d,
    export_freecad_profile_spec,
    export_ingetrazo_scene_spec,
    export_obj,
    render_ionic_volute_svg,
    render_vignola_entasis_svg,
    verify_watertight,
)

__all__ = ["main", "run"]


def run(order: str = "corinthian", module_mm: int = 300) -> dict[str, Any]:
    """Build exact 2D/3D Vignola parametric metrics for one classical order.

    Args:
        order: Order slug (``"tuscan"`` through ``"composite"``).
        module_mm: Lower column shaft radius ``M`` in millimeters.

    Returns:
        Dictionary summarizing exact rational ratios and watertight 3D mesh metrics.
    """
    spec = VIGNOLA_ORDERS[order]
    m_val = Fraction(module_mm, 1)
    ingetrazo = export_ingetrazo_scene_spec(order, module_mm=m_val)
    freecad = export_freecad_profile_spec(order, module_mm=m_val)
    return {
        "order": spec.slug,
        "title": spec.title,
        "italian_title": spec.italian_title,
        "parts_per_module": spec.parts_per_module,
        "pedestal_m": str(spec.pedestal_m),
        "column_m": str(spec.column_m),
        "entablature_m": str(spec.entablature_m),
        "total_m": str(spec.total_m),
        "ingetrazo": ingetrazo,
        "freecad": freecad,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for inspecting Vignola proportions and exporting 2D/3D models.

    Args:
        argv: Optional argument list.

    Returns:
        Zero exit status on success.
    """
    parser = argparse.ArgumentParser(
        prog="vignola",
        description="Vignola (1562) Five Orders modular calculator and 2D/3D model exporter.",
    )
    parser.add_argument(
        "--order",
        choices=sorted(VIGNOLA_ORDERS.keys()),
        default="corinthian",
        help="Classical order to compute (default: corinthian)",
    )
    parser.add_argument(
        "--module-mm",
        type=int,
        default=300,
        help="Module M (lower shaft radius) in millimeters (default: 300)",
    )
    parser.add_argument(
        "--export-dir",
        type=Path,
        default=None,
        help="Optional output directory to write SVGs, OBJ mesh, and IngeTrazo/FreeCAD JSON",
    )
    parser.add_argument("--json", action="store_true", help="Print structured JSON summary")
    args = parser.parse_args(argv)

    summary = run(order=args.order, module_mm=args.module_mm)
    if args.export_dir is not None:
        out_dir: Path = args.export_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        mesh = build_order_mesh_3d(args.order, module_mm=Fraction(args.module_mm, 1))
        unpaired, non_manifold = verify_watertight(mesh)
        if unpaired != 0 or non_manifold != 0:
            raise RuntimeError(
                f"3D mesh failed watertight check: unpaired={unpaired}, non_manifold={non_manifold}"
            )
        (out_dir / f"vignola_entasis_{args.order}.svg").write_text(
            render_vignola_entasis_svg(args.order), encoding="utf-8"
        )
        (out_dir / "vignola_ionic_volute.svg").write_text(
            render_ionic_volute_svg(), encoding="utf-8"
        )
        (out_dir / f"vignola_{args.order}.obj").write_text(
            export_obj(mesh), encoding="utf-8"
        )
        (out_dir / f"vignola_{args.order}_ingetrazo.json").write_text(
            json.dumps(summary["ingetrazo"], indent=2) + "\n", encoding="utf-8"
        )
        (out_dir / f"vignola_{args.order}_freecad.json").write_text(
            json.dumps(summary["freecad"], indent=2) + "\n", encoding="utf-8"
        )

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"{summary['title']} ({summary['italian_title']}): "
            f"Pedestal={summary['pedestal_m']}M, Column={summary['column_m']}M, "
            f"Entablature={summary['entablature_m']}M, Total={summary['total_m']}M "
            f"(watertight={summary['ingetrazo']['mesh_metrics']['watertight']})"
        )
    return 0
