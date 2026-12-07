"""Executable 2D exact-rational and 3D component solid models for Vignola (1562)."""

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
from .render_3d import (
    render_all_3d_studio_plates,
    render_capitals_compare_png,
    render_five_orders_lineup_png,
    render_order_triptych_png,
)
from .solid_3d import (
    COMPONENT_ORDER,
    ComponentMesh3D,
    OrderMesh3D,
    build_order_components_3d,
    build_order_mesh_3d,
    export_component_obj,
    export_five_orders_webgl_scene,
    export_freecad_profile_spec,
    export_ingetrazo_scene_spec,
    export_mtl,
    export_obj,
    export_webgl_scene_json,
    verify_watertight,
)

__all__ = [
    "COMPONENT_ORDER",
    "IONIC_VOLUTE_CENTERS",
    "VIGNOLA_ORDERS",
    "ComponentMesh3D",
    "OrderMesh3D",
    "VignolaOrderSpec",
    "build_order_components_3d",
    "build_order_mesh_3d",
    "entasis_profile",
    "export_component_obj",
    "export_five_orders_webgl_scene",
    "export_freecad_profile_spec",
    "export_ingetrazo_scene_spec",
    "export_mtl",
    "export_obj",
    "export_webgl_scene_json",
    "ionic_volute_arcs",
    "render_all_3d_studio_plates",
    "render_capitals_compare_png",
    "render_five_orders_lineup_png",
    "render_ionic_volute_svg",
    "render_order_triptych_png",
    "render_vignola_entasis_svg",
    "verify_watertight",
]
