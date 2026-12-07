"""Public package interface for ``phiarchitect.vignola``."""

from __future__ import annotations

from .app import main, run
from .assemble import assemble_edition
from .models import (
    IONIC_VOLUTE_CENTERS,
    VIGNOLA_ORDERS,
    OrderMesh3D,
    VignolaOrderSpec,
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

__version__ = "0.1.0"

__all__ = [
    "IONIC_VOLUTE_CENTERS",
    "OrderMesh3D",
    "VIGNOLA_ORDERS",
    "VignolaOrderSpec",
    "__version__",
    "assemble_edition",
    "build_order_mesh_3d",
    "entasis_profile",
    "export_freecad_profile_spec",
    "export_ingetrazo_scene_spec",
    "export_obj",
    "ionic_volute_arcs",
    "main",
    "render_ionic_volute_svg",
    "render_vignola_entasis_svg",
    "run",
    "verify_watertight",
]
