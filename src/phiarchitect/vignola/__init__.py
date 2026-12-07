"""Public package interface for ``phiarchitect.vignola``."""

from __future__ import annotations

from .app import main, run
from .assemble import assemble_edition
from .models import (
    COMPONENT_ORDER,
    IONIC_VOLUTE_CENTERS,
    VIGNOLA_ORDERS,
    ComponentMesh3D,
    OrderMesh3D,
    VignolaOrderSpec,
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
    render_all_3d_studio_plates,
    render_capitals_compare_png,
    render_five_orders_lineup_png,
    render_ionic_volute_svg,
    render_order_triptych_png,
    render_vignola_entasis_svg,
    verify_watertight,
)

__version__ = "0.2.0"

__all__ = [
    "COMPONENT_ORDER",
    "IONIC_VOLUTE_CENTERS",
    "VIGNOLA_ORDERS",
    "ComponentMesh3D",
    "OrderMesh3D",
    "VignolaOrderSpec",
    "__version__",
    "assemble_edition",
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
    "main",
    "render_all_3d_studio_plates",
    "render_capitals_compare_png",
    "render_five_orders_lineup_png",
    "render_ionic_volute_svg",
    "render_order_triptych_png",
    "render_vignola_entasis_svg",
    "run",
    "verify_watertight",
]
