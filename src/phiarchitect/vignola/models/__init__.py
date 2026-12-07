"""Exact 2D geometric constructions and watertight 3D solid models for Vignola's Five Orders."""

from __future__ import annotations

from .geometry_2d import (
    IONIC_VOLUTE_CENTERS,
    VIGNOLA_ORDERS,
    VignolaOrderSpec,
    entasis_profile,
    ionic_volute_arcs,
    render_ionic_volute_svg,
    render_vignola_entasis_svg,
)
from .solid_3d import (
    OrderMesh3D,
    build_order_mesh_3d,
    export_freecad_profile_spec,
    export_ingetrazo_scene_spec,
    export_obj,
    verify_watertight,
)

__all__ = [
    "IONIC_VOLUTE_CENTERS",
    "VIGNOLA_ORDERS",
    "OrderMesh3D",
    "VignolaOrderSpec",
    "build_order_mesh_3d",
    "entasis_profile",
    "export_freecad_profile_spec",
    "export_ingetrazo_scene_spec",
    "export_obj",
    "ionic_volute_arcs",
    "render_ionic_volute_svg",
    "render_vignola_entasis_svg",
    "verify_watertight",
]
