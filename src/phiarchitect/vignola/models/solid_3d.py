"""Order-specific watertight 3D architectural component models for Vignola's Five Orders.

Models **every one of Vignola's Five Orders** (Tuscan, Doric, Ionic, Corinthian, Composite)
as **9 individually watertight, order-specific 2-manifold 3D classical components** (45 total):

1. ``pedestal_base`` — Stepped plinth & base moldings
2. ``pedestal_dado`` — Monolithic or recessed-panel die
3. ``pedestal_cornice`` — Mitered projecting pedestal cap (*cimasa*)
4. ``column_base`` — Tuscan, Doric, Vignola Ionic double-scotia, or Attic-Corinthian base
5. ``column_shaft`` — Exact Plate XXXI entasis shaft (smooth Tuscan, 20 sharp Doric flutes,
   or 24 filleted Ionic/Corinthian/Composite flutes)
6. ``column_capital`` — Order-specific sculpted capital (Tuscan ovolo, Doric annulets/rosettes,
   Ionic Plate XX twin spiral volutes & bolsters, Corinthian 16 curved acanthus leaves + helices
   + concave abacus, Composite acanthus + diagonal Ionic volutes + concave abacus)
7. ``architrave`` — Stepped fasciae (plus Doric taenia, regulae & guttae)
8. ``frieze`` — Monolithic, Doric 3D triglyphs & metope phiale medallions, or pulvinated Ionic
9. ``cornice`` — Mitered corona & cyma recta (plus Doric mutules, Ionic dentils,
   Corinthian dentils + S-scroll modillions, Composite double-console brackets)

Exports Wavefront ``.obj``/``.mtl`` (full order + per-component), zero-dependency WebGL2 JSON
scene bundles (with sharp crease edges and vertical explode metadata), IngeTrazo BIM/IFC
descriptors, and FreeCAD ``maker`` profile specs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from .geometry_2d import VIGNOLA_ORDERS, VignolaOrderSpec, entasis_profile
from .mesh_primitives import (
    Tri,
    Vec3,
    append_box,
    append_concave_abacus,
    append_curved_acanthus_leaf,
    append_cylinder_axis_y,
    append_fluted_shaft,
    append_molded_square,
    append_revolved_solid,
    append_volute_scroll,
    compute_crease_edges,
)
from .mesh_primitives import verify_watertight as _verify_raw_watertight

__all__ = [
    "COMPONENT_ORDER",
    "ComponentMesh3D",
    "OrderMesh3D",
    "build_order_components_3d",
    "build_order_mesh_3d",
    "export_component_obj",
    "export_five_orders_webgl_scene",
    "export_freecad_profile_spec",
    "export_ingetrazo_scene_spec",
    "export_mtl",
    "export_obj",
    "export_webgl_scene_json",
    "verify_watertight",
]

COMPONENT_ORDER: tuple[str, ...] = (
    "pedestal_base",
    "pedestal_dado",
    "pedestal_cornice",
    "column_base",
    "column_shaft",
    "column_capital",
    "architrave",
    "frieze",
    "cornice",
)

# Subtle architectural warm-travertine / limestone palette differentiating classical members
_COMPONENT_META: dict[str, tuple[str, str, str, tuple[float, float, float]]] = {
    "pedestal_base": (
        "Pedestal Base", "Basamento del Piedistallo", "IfcFooting", (0.76, 0.72, 0.65)
    ),
    "pedestal_dado": (
        "Pedestal Dado", "Dado del Piedistallo", "IfcFooting", (0.83, 0.79, 0.72)
    ),
    "pedestal_cornice": (
        "Pedestal Cornice", "Cimasa del Piedistallo", "IfcFooting", (0.79, 0.75, 0.68)
    ),
    "column_base": ("Column Base", "Base della Colonna", "IfcColumn", (0.86, 0.82, 0.75)),
    "column_shaft": ("Column Shaft", "Fusto della Colonna", "IfcColumn", (0.91, 0.87, 0.80)),
    "column_capital": ("Column Capital", "Capitello", "IfcColumn", (0.88, 0.81, 0.67)),
    "architrave": ("Architrave", "Architrave", "IfcBeam", (0.84, 0.80, 0.73)),
    "frieze": ("Frieze", "Fregio", "IfcBeam", (0.80, 0.75, 0.67)),
    "cornice": ("Cornice", "Cornice", "IfcBeam", (0.87, 0.83, 0.76)),
}

# Exact Vignola pedestal vertical split: (base_m, cornice_m); dado_m = pedestal_m - base - cornice
_PEDESTAL_SPLITS: dict[str, tuple[Fraction, Fraction]] = {
    "tuscan": (Fraction(1, 2), Fraction(1, 2)),
    "doric": (Fraction(5, 6), Fraction(1, 2)),
    "ionic": (Fraction(5, 6), Fraction(2, 3)),
    "corinthian": (Fraction(1, 1), Fraction(5, 6)),
    "composite": (Fraction(1, 1), Fraction(5, 6)),
}

_PLATE_REFS: dict[str, dict[str, str]] = {
    "tuscan": {
        "pedestal_base": "Pl. V–VI",
        "pedestal_dado": "Pl. V–VI",
        "pedestal_cornice": "Pl. V–VI",
        "column_base": "Pl. VI",
        "column_shaft": "Pl. IV, XXXI",
        "column_capital": "Pl. VII–VIII",
        "architrave": "Pl. VII–VIII",
        "frieze": "Pl. VII–VIII",
        "cornice": "Pl. VII–VIII",
    },
    "doric": {
        "pedestal_base": "Pl. X–XI",
        "pedestal_dado": "Pl. X–XI",
        "pedestal_cornice": "Pl. X–XI",
        "column_base": "Pl. XI",
        "column_shaft": "Pl. IX, XXXI",
        "column_capital": "Pl. XII–XIII",
        "architrave": "Pl. XII–XIV",
        "frieze": "Pl. XII–XIV",
        "cornice": "Pl. XIII–XIV",
    },
    "ionic": {
        "pedestal_base": "Pl. XVI–XVII",
        "pedestal_dado": "Pl. XVI–XVII",
        "pedestal_cornice": "Pl. XVI–XVII",
        "column_base": "Pl. XVII",
        "column_shaft": "Pl. XV, XXXI",
        "column_capital": "Pl. XVIII–XX",
        "architrave": "Pl. XVIII–XIX",
        "frieze": "Pl. XVIII–XIX",
        "cornice": "Pl. XVIII–XIX",
    },
    "corinthian": {
        "pedestal_base": "Pl. XXIII",
        "pedestal_dado": "Pl. XXIII",
        "pedestal_cornice": "Pl. XXIII",
        "column_base": "Pl. XXV",
        "column_shaft": "Pl. XXI, XXXI",
        "column_capital": "Pl. XXV–XXVI",
        "architrave": "Pl. XXV–XXVI",
        "frieze": "Pl. XXV–XXVI",
        "cornice": "Pl. XXV–XXVI",
    },
    "composite": {
        "pedestal_base": "Pl. XXVII–XXVIII",
        "pedestal_dado": "Pl. XXVII–XXVIII",
        "pedestal_cornice": "Pl. XXVII–XXVIII",
        "column_base": "Pl. XXVIII–XXIX",
        "column_shaft": "Pl. XXVII, XXXI",
        "column_capital": "Pl. XXIX–XXX",
        "architrave": "Pl. XXIX–XXX",
        "frieze": "Pl. XXIX–XXX",
        "cornice": "Pl. XXIX–XXX",
    },
}


@dataclass(frozen=True, slots=True)
class ComponentMesh3D:
    """Single closed 2-manifold 3D classical component within a Vignola order."""

    order_slug: str
    name: str
    title: str
    italian_name: str
    ifc_class: str
    plate_ref: str
    height_m: Fraction
    z_start_m: Fraction
    z_end_m: Fraction
    module_mm: Fraction
    color_rgb: tuple[float, float, float]
    vertices: tuple[Vec3, ...]
    faces: tuple[Tri, ...]

    @property
    def height_mm(self) -> float:
        """Exact height of this component in millimeters."""
        return float(self.height_m * self.module_mm)


@dataclass(frozen=True, slots=True)
class OrderMesh3D:
    """Closed 2-manifold 3D mesh of a complete classical order (9 named components)."""

    order_slug: str
    module_mm: Fraction
    vertices: tuple[Vec3, ...]
    faces: tuple[Tri, ...]
    part_groups: dict[str, tuple[int, int]]
    components: tuple[ComponentMesh3D, ...] = ()


def verify_watertight(mesh: OrderMesh3D | ComponentMesh3D) -> tuple[int, int]:
    """Verify exact 2-manifold watertightness of an order or individual component mesh.

    Args:
        mesh: Built :class:`OrderMesh3D` or :class:`ComponentMesh3D` solid.

    Returns:
        ``(unpaired_edge_count, non_manifold_edge_count)`` — ``(0, 0)`` certifies watertightness.
    """
    return _verify_raw_watertight(mesh.vertices, mesh.faces)


def _scale_profile(
    profile_rel: list[tuple[float, float]], z0: float, height: float, m: float
) -> list[tuple[float, float]]:
    """Convert normalized ``(width_in_M, frac_of_height)`` into ``(meters, z_meters)``."""
    return [(w_m * m, z0 + t * height) for w_m, t in profile_rel]


def _build_pedestal_base(slug: str, z0: float, h: float, m: float) -> tuple[list[Vec3], list[Tri]]:
    verts: list[Vec3] = []
    faces: list[Tri] = []
    if slug == "tuscan":
        prof = [
            (1.75, 0.00), (1.75, 0.52), (1.62, 0.56),
            (1.52, 0.72), (1.46, 0.86), (1.46, 0.94), (1.36, 1.00),
        ]
    elif slug == "doric":
        prof = [
            (1.82, 0.00), (1.82, 0.44), (1.70, 0.48),
            (1.74, 0.58), (1.66, 0.68), (1.54, 0.78),
            (1.48, 0.88), (1.48, 0.94), (1.38, 1.00),
        ]
    else:
        prof = [
            (1.86, 0.00), (1.86, 0.36), (1.72, 0.40),
            (1.76, 0.50), (1.68, 0.58), (1.58, 0.68),
            (1.62, 0.76), (1.50, 0.86), (1.48, 0.94), (1.38, 1.00),
        ]
    append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
    return verts, faces


def _build_pedestal_dado(slug: str, z0: float, h: float, m: float) -> tuple[list[Vec3], list[Tri]]:
    verts: list[Vec3] = []
    faces: list[Tri] = []
    hw = (1.34 if slug == "tuscan" else 1.36) * m
    append_box(verts, faces, -hw, hw, -hw, hw, z0, z0 + h)
    # Recessed decorative panel frames on Ionic, Corinthian, and Composite pedestals
    if slug in {"ionic", "corinthian", "composite"}:
        pad = 0.05 * m
        inset = 0.24 * m
        bar = 0.14 * m
        z_lo = z0 + 0.10 * h
        z_hi = z0 + 0.90 * h
        w_in = hw - inset
        # Four perimeter frame rails on each of the 4 vertical dado faces
        for sign in (-1.0, 1.0):
            # Front/Back (-Y/+Y)
            y0, y1 = (sign * hw, sign * (hw + pad)) if sign > 0 else (sign * (hw + pad), sign * hw)
            append_box(verts, faces, -w_in, w_in, y0, y1, z_lo, z_lo + bar)
            append_box(verts, faces, -w_in, w_in, y0, y1, z_hi - bar, z_hi)
            append_box(verts, faces, -w_in, -w_in + bar, y0, y1, z_lo + bar, z_hi - bar)
            append_box(verts, faces, w_in - bar, w_in, y0, y1, z_lo + bar, z_hi - bar)
            # Left/Right (-X/+X)
            x0, x1 = (sign * hw, sign * (hw + pad)) if sign > 0 else (sign * (hw + pad), sign * hw)
            append_box(verts, faces, x0, x1, -w_in, w_in, z_lo, z_lo + bar)
            append_box(verts, faces, x0, x1, -w_in, w_in, z_hi - bar, z_hi)
            append_box(verts, faces, x0, x1, -w_in, -w_in + bar, z_lo + bar, z_hi - bar)
            append_box(verts, faces, x0, x1, w_in - bar, w_in, z_lo + bar, z_hi - bar)
    return verts, faces


def _build_pedestal_cornice(
    slug: str, z0: float, h: float, m: float
) -> tuple[list[Vec3], list[Tri]]:
    verts: list[Vec3] = []
    faces: list[Tri] = []
    if slug == "tuscan":
        prof = [
            (1.36, 0.00), (1.46, 0.16), (1.56, 0.34),
            (1.74, 0.42), (1.74, 0.78), (1.78, 0.90), (1.78, 1.00),
        ]
    elif slug == "doric":
        prof = [
            (1.38, 0.00), (1.48, 0.14), (1.60, 0.30),
            (1.78, 0.36), (1.78, 0.68), (1.84, 0.82), (1.84, 1.00),
        ]
    else:
        prof = [
            (1.38, 0.00), (1.46, 0.10), (1.54, 0.22), (1.66, 0.34),
            (1.82, 0.40), (1.82, 0.68), (1.88, 0.84), (1.90, 0.94), (1.90, 1.00),
        ]
    append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
    return verts, faces


def _build_column_base(slug: str, z0: float, h: float, m: float) -> tuple[list[Vec3], list[Tri]]:
    verts: list[Vec3] = []
    faces: list[Tri] = []
    plinth_hw = (1.35 if slug in {"tuscan", "doric"} else 1.38) * m
    if slug == "tuscan":
        # Vignola Pl. VI: 1/2 M square plinth + 1/2 M bold semicircular torus + fillet
        z_p = z0 + 0.50 * h
        append_box(verts, faces, -plinth_hw, plinth_hw, -plinth_hw, plinth_hw, z0, z_p)
        prof = [
            (1.26, 0.50), (1.33, 0.62), (1.34, 0.72), (1.28, 0.84),
            (1.14, 0.92), (1.14, 0.97), (1.03, 1.00),
        ]
    elif slug == "doric":
        # Vignola Pl. XI: square plinth + bold torus + astragal/bead + fillet
        z_p = z0 + 0.50 * h
        append_box(verts, faces, -plinth_hw, plinth_hw, -plinth_hw, plinth_hw, z0, z_p)
        prof = [
            (1.26, 0.50), (1.34, 0.60), (1.34, 0.72), (1.22, 0.82),
            (1.16, 0.86), (1.20, 0.90), (1.15, 0.94), (1.12, 0.97), (1.03, 1.00),
        ]
    elif slug == "ionic":
        # Vignola Pl. XVII signature Ionic base: plinth + torus + double scotia + twin astragals
        z_p = z0 + 0.34 * h
        append_box(verts, faces, -plinth_hw, plinth_hw, -plinth_hw, plinth_hw, z0, z_p)
        prof = [
            (1.28, 0.34), (1.36, 0.42), (1.34, 0.50), (1.22, 0.56),
            (1.15, 0.63), (1.23, 0.69), (1.19, 0.73), (1.23, 0.77),
            (1.13, 0.84), (1.22, 0.92), (1.14, 0.96), (1.03, 1.00),
        ]
    elif slug == "corinthian":
        # Vignola Pl. XXV Attic-Corinthian: plinth + lower torus + scotia + astragals + upper torus
        z_p = z0 + 0.33 * h
        append_box(verts, faces, -plinth_hw, plinth_hw, -plinth_hw, plinth_hw, z0, z_p)
        prof = [
            (1.30, 0.33), (1.38, 0.42), (1.36, 0.50), (1.22, 0.56),
            (1.15, 0.63), (1.22, 0.68), (1.19, 0.72), (1.22, 0.76),
            (1.13, 0.82), (1.24, 0.90), (1.22, 0.96), (1.03, 1.00),
        ]
    else:
        # Composite Pl. XXIX Attic base: plinth + lower torus + deep scotia + upper torus
        z_p = z0 + 0.34 * h
        append_box(verts, faces, -plinth_hw, plinth_hw, -plinth_hw, plinth_hw, z0, z_p)
        prof = [
            (1.30, 0.34), (1.38, 0.44), (1.35, 0.54), (1.22, 0.60),
            (1.14, 0.70), (1.20, 0.78), (1.27, 0.86), (1.24, 0.94),
            (1.12, 0.97), (1.03, 1.00),
        ]
    append_revolved_solid(verts, faces, _scale_profile(prof, z0, h, m), segments=32)
    return verts, faces


def _build_column_shaft(
    spec: VignolaOrderSpec, z0: float, m: float
) -> tuple[list[Vec3], list[Tri]]:
    verts: list[Vec3] = []
    faces: list[Tri] = []
    stations = entasis_profile(spec.slug, samples=16)
    shaft_h = float(spec.shaft_m) * m
    r_top = float(spec.upper_radius_m) * m

    # Build continuous profile with lower apophyge + Plate XXXI entasis + upper astragal
    pts: list[tuple[float, float]] = [
        (1.06 * m, z0),
        (1.02 * m, z0 + 0.014 * shaft_h),
    ]
    for r_m, z_m in stations[1:-1]:
        pts.append((float(r_m) * m, z0 + float(z_m) * m))
    # Upper astragal collar (rounded bead + cincture fillet at top of shaft)
    z_neck = z0 + shaft_h
    pts.extend(
        [
            (r_top, z_neck - 0.028 * shaft_h),
            (r_top * 1.06, z_neck - 0.020 * shaft_h),
            (r_top * 1.11, z_neck - 0.011 * shaft_h),
            (r_top * 1.04, z_neck - 0.004 * shaft_h),
            (r_top, z_neck),
        ]
    )

    if spec.slug == "tuscan":
        append_fluted_shaft(verts, faces, pts, flute_count=0)
    elif spec.slug == "doric":
        append_fluted_shaft(
            verts,
            faces,
            pts,
            flute_count=20,
            sharp_arris=True,
            flute_depth_ratio=0.068,
            steps_per_flute=4,
            z_flute_start=z0 + 0.03 * shaft_h,
            z_flute_end=z_neck - 0.04 * shaft_h,
        )
    else:
        append_fluted_shaft(
            verts,
            faces,
            pts,
            flute_count=24,
            sharp_arris=False,
            flute_depth_ratio=0.065,
            steps_per_flute=4,
            z_flute_start=z0 + 0.03 * shaft_h,
            z_flute_end=z_neck - 0.04 * shaft_h,
        )
    return verts, faces


def _build_column_capital(
    spec: VignolaOrderSpec, z0: float, h: float, m: float
) -> tuple[list[Vec3], list[Tri]]:
    verts: list[Vec3] = []
    faces: list[Tri] = []
    r_top = float(spec.upper_radius_m) * m

    if spec.slug == "tuscan":
        # Pl. VII-VIII: 1/3 necking (colarino), 1/3 fillet + bold ovolo echinus, 1/3 square abacus
        body = [
            (r_top / m, 0.00), (r_top / m, 0.30),
            (r_top / m * 1.08, 0.34), (r_top / m * 1.08, 0.40),
            (r_top / m * 1.24, 0.50), (r_top / m * 1.36, 0.62), (r_top / m * 1.40, 0.68),
        ]
        append_revolved_solid(verts, faces, _scale_profile(body, z0, h, m), segments=32)
        abacus = [(1.24, 0.68), (1.24, 0.90), (1.30, 0.93), (1.30, 1.00)]
        append_molded_square(verts, faces, _scale_profile(abacus, z0, h, m))

    elif spec.slug == "doric":
        # Pl. XII-XIII: necking + 3 annulets + bold ovolo + square abacus + cymatium + neck rosettes
        body = [
            (r_top / m, 0.00), (r_top / m, 0.32),
            (r_top / m * 1.07, 0.36), (r_top / m * 1.12, 0.40), (r_top / m * 1.17, 0.44),
            (r_top / m * 1.32, 0.54), (r_top / m * 1.42, 0.64), (r_top / m * 1.44, 0.68),
        ]
        append_revolved_solid(verts, faces, _scale_profile(body, z0, h, m), segments=32)
        abacus = [(1.26, 0.68), (1.26, 0.86), (1.34, 0.92), (1.36, 1.00)]
        append_molded_square(verts, faces, _scale_profile(abacus, z0, h, m))
        # Four small carved Doric necking rosettes on cardinal axes
        z_ros = z0 + 0.16 * h
        for sign in (-1.0, 1.0):
            y0, y1 = (sign * r_top, sign * (r_top + 0.07 * m))
            append_cylinder_axis_y(
                verts, faces, 0.0, z_ros, 0.10 * m, 0.08 * m, y0, y1, segments=10
            )

    elif spec.slug == "ionic":
        # Pl. XVIII-XX: echinus + twin 3D Plate XX spiral volutes (front/back) + bolsters + abacus
        body = [
            (r_top / m, 0.00), (r_top / m * 1.10, 0.14),
            (r_top / m * 1.30, 0.36), (r_top / m * 1.34, 0.58), (r_top / m * 1.24, 0.72),
        ]
        append_revolved_solid(verts, faces, _scale_profile(body, z0, h, m), segments=32)
        # Cushion channel linking left and right volutes
        append_box(
            verts, faces, -1.16 * m, 1.16 * m, -0.96 * m, 0.96 * m, z0 + 0.40 * h, z0 + 0.74 * h
        )
        # Twin 3D Spiral Volutes + lateral bolsters (baltei) on left (-X) and right (+X)
        vol_r = 0.52 * m
        eye_x = 1.08 * m
        eye_z = z0 + 0.14 * h  # Drooping below the necking per Plate XX!
        for sx in (-1.0, 1.0):
            # Horizontal bolster cylinder (balteus) spanning front-to-back along Y
            append_cylinder_axis_y(
                verts,
                faces,
                sx * eye_x,
                eye_z,
                0.76 * vol_r,
                0.76 * vol_r,
                -0.96 * m,
                0.96 * m,
                segments=18,
            )
            # Front (-Y) and Back (+Y) sculpted spiral scroll discs with raised eye bosses
            append_volute_scroll(
                verts,
                faces,
                eye_x=sx * eye_x,
                eye_z=eye_z,
                y_front=-1.10 * m,
                y_back=-0.92 * m,
                outer_radius=vol_r,
                side_sign=sx,
                segments=22,
            )
            append_volute_scroll(
                verts,
                faces,
                eye_x=sx * eye_x,
                eye_z=eye_z,
                y_front=0.92 * m,
                y_back=1.10 * m,
                outer_radius=vol_r,
                side_sign=sx,
                segments=22,
            )
        # Molded Ionic abacus crowning the volute cushion
        abacus = [(1.14, 0.72), (1.20, 0.84), (1.26, 0.92), (1.28, 1.00)]
        append_molded_square(verts, faces, _scale_profile(abacus, z0, h, m))

    elif spec.slug == "corinthian":
        # Pl. XXV-XXVI (2 1/3 M): bell + 16 acanthus leaves + 8 corner helices + concave abacus
        bell = [
            (r_top / m, 0.00), (r_top / m * 1.04, 0.25),
            (r_top / m * 1.15, 0.55), (r_top / m * 1.32, 0.78),
            (r_top / m * 1.46, 0.86), (r_top / m * 1.34, 0.88),
        ]
        append_revolved_solid(verts, faces, _scale_profile(bell, z0, h, m), segments=32)
        # Lower ring of 8 sculpted 3D acanthus leaves (prima corona)
        for k in range(8):
            ang = (2.0 * math.pi * k) / 8.0
            append_curved_acanthus_leaf(
                verts,
                faces,
                angle_rad=ang,
                r_inner=r_top * 0.98,
                z0=z0 + 0.02 * h,
                leaf_h=0.40 * h,
                half_width=0.22 * m,
                thickness=0.10 * m,
                curl_out=0.26 * m,
            )
        # Upper staggered ring of 8 tall acanthus leaves (seconda corona)
        for k in range(8):
            ang = (2.0 * math.pi * (k + 0.5)) / 8.0
            append_curved_acanthus_leaf(
                verts,
                faces,
                angle_rad=ang,
                r_inner=r_top * 1.05,
                z0=z0 + 0.24 * h,
                leaf_h=0.48 * h,
                half_width=0.23 * m,
                thickness=0.10 * m,
                curl_out=0.34 * m,
            )
        # 4 pairs of diagonal corner helices supporting the concave abacus tips
        for k in range(4):
            ang = math.radians(45.0 + 90.0 * k)
            append_curved_acanthus_leaf(
                verts,
                faces,
                angle_rad=ang,
                r_inner=r_top * 1.12,
                z0=z0 + 0.52 * h,
                leaf_h=0.35 * h,
                half_width=0.18 * m,
                thickness=0.11 * m,
                curl_out=0.52 * m,
            )
        # Concave-sided molded Corinthian Abacus (Pl. XXVI)
        abacus_prof = [(1.52, 0.86), (1.56, 0.92), (1.64, 0.97), (1.66, 1.00)]
        append_concave_abacus(
            verts,
            faces,
            _scale_profile(abacus_prof, z0, h, m),
            concavity=0.18,
            corner_clip=0.08,
            samples_per_side=8,
        )
        # 4 central abacus fleuron blossoms
        z_fl = z0 + 0.93 * h
        for sign in (-1.0, 1.0):
            y0, y1 = (sign * 1.24 * m, sign * 1.38 * m)
            append_cylinder_axis_y(verts, faces, 0.0, z_fl, 0.14 * m, 0.11 * m, y0, y1, segments=10)

    else:
        # Composite Pl. XXIX-XXX (2 1/3 M): 2 acanthus rings + ovolo + 4 volutes + concave abacus
        bell = [
            (r_top / m, 0.00), (r_top / m * 1.04, 0.26),
            (r_top / m * 1.16, 0.54), (r_top / m * 1.26, 0.66),
            (r_top / m * 1.44, 0.76), (r_top / m * 1.46, 0.84), (r_top / m * 1.32, 0.86),
        ]
        append_revolved_solid(verts, faces, _scale_profile(bell, z0, h, m), segments=32)
        for k in range(8):
            ang = (2.0 * math.pi * k) / 8.0
            append_curved_acanthus_leaf(
                verts,
                faces,
                angle_rad=ang,
                r_inner=r_top * 0.98,
                z0=z0 + 0.02 * h,
                leaf_h=0.34 * h,
                half_width=0.22 * m,
                thickness=0.10 * m,
                curl_out=0.25 * m,
            )
        for k in range(8):
            ang = (2.0 * math.pi * (k + 0.5)) / 8.0
            append_curved_acanthus_leaf(
                verts,
                faces,
                angle_rad=ang,
                r_inner=r_top * 1.04,
                z0=z0 + 0.22 * h,
                leaf_h=0.38 * h,
                half_width=0.22 * m,
                thickness=0.10 * m,
                curl_out=0.31 * m,
            )
        # 4 bold diagonal Composite volute scrolls beneath the concave abacus horns
        for k in range(4):
            ang = math.radians(45.0 + 90.0 * k)
            append_curved_acanthus_leaf(
                verts,
                faces,
                angle_rad=ang,
                r_inner=r_top * 1.18,
                z0=z0 + 0.54 * h,
                leaf_h=0.33 * h,
                half_width=0.26 * m,
                thickness=0.18 * m,
                curl_out=0.58 * m,
            )
        abacus_prof = [(1.52, 0.86), (1.58, 0.92), (1.65, 0.97), (1.68, 1.00)]
        append_concave_abacus(
            verts,
            faces,
            _scale_profile(abacus_prof, z0, h, m),
            concavity=0.16,
            corner_clip=0.07,
            samples_per_side=8,
        )
        z_fl = z0 + 0.93 * h
        for sign in (-1.0, 1.0):
            y0, y1 = (sign * 1.28 * m, sign * 1.42 * m)
            append_cylinder_axis_y(verts, faces, 0.0, z_fl, 0.14 * m, 0.11 * m, y0, y1, segments=10)

    return verts, faces


def _build_architrave(slug: str, z0: float, h: float, m: float) -> tuple[list[Vec3], list[Tri]]:
    verts: list[Vec3] = []
    faces: list[Tri] = []
    if slug == "tuscan":
        prof = [(1.02, 0.00), (1.02, 0.78), (1.16, 0.82), (1.16, 1.00)]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
    elif slug == "doric":
        # Two fasciae + taenia + projecting regulae & 6 guttae drops under each triglyph
        prof = [
            (1.00, 0.00), (1.00, 0.34), (1.06, 0.36), (1.06, 0.80),
            (1.18, 0.83), (1.18, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
        # Regulae + 6 hanging guttae centered on each of the 4 faces
        reg_w = 0.50 * m
        reg_d = 0.10 * m
        z_tae = z0 + 0.80 * h
        z_reg = z_tae - 0.08 * h
        z_gut = z_reg - 0.12 * h
        for sign in (-1.0, 1.0):
            # Front/Back (-Y/+Y)
            y0, y1 = (1.06 * m, 1.06 * m + reg_d) if sign > 0 else (-1.06 * m - reg_d, -1.06 * m)
            append_box(verts, faces, -reg_w, reg_w, y0, y1, z_reg, z_tae)
            for gi in range(6):
                gx = -reg_w + (gi + 0.5) * (2.0 * reg_w / 6.0)
                append_box(verts, faces, gx - 0.04 * m, gx + 0.04 * m, y0, y1, z_gut, z_reg)
            # Left/Right (-X/+X)
            x0, x1 = (1.06 * m, 1.06 * m + reg_d) if sign > 0 else (-1.06 * m - reg_d, -1.06 * m)
            append_box(verts, faces, x0, x1, -reg_w, reg_w, z_reg, z_tae)
            for gi in range(6):
                gy = -reg_w + (gi + 0.5) * (2.0 * reg_w / 6.0)
                append_box(verts, faces, x0, x1, gy - 0.04 * m, gy + 0.04 * m, z_gut, z_reg)
    elif slug == "ionic":
        # Three stepped fasciae + crowning cyma reversa & fillet
        prof = [
            (0.98, 0.00), (0.98, 0.24),
            (1.04, 0.26), (1.04, 0.52),
            (1.10, 0.54), (1.10, 0.80),
            (1.22, 0.90), (1.24, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
    elif slug == "corinthian":
        # Three stepped fasciae divided by projecting bead astragals + rich crown
        prof = [
            (0.96, 0.00), (0.96, 0.22), (1.02, 0.25),
            (1.02, 0.48), (1.09, 0.51),
            (1.09, 0.74), (1.16, 0.80), (1.26, 0.90), (1.28, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
    else:
        # Composite: two bold stepped fasciae + cyma + ovolo crown
        prof = [
            (0.98, 0.00), (0.98, 0.34), (1.06, 0.40),
            (1.06, 0.74), (1.18, 0.84), (1.26, 0.94), (1.28, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
    return verts, faces


def _build_frieze(slug: str, z0: float, h: float, m: float) -> tuple[list[Vec3], list[Tri]]:
    verts: list[Vec3] = []
    faces: list[Tri] = []
    if slug == "doric":
        # Recessed frieze + 3D projecting Triglyphs (3 femora bars + cap) + Metope medallions
        hw = 1.04 * m
        append_box(verts, faces, -hw, hw, -hw, hw, z0, z0 + h)
        # Triglyphs centered on each of the 4 faces (width = 1.0 M = 2 * 0.50 M)
        trig_half = 0.50 * m
        proj = 0.14 * m
        z_cap = z0 + 0.88 * h
        # 3 vertical femora bars separated by 2 glyph channels across triglyph width
        bar_w = (2.0 * trig_half) / 6.0
        bar_centers = (-2.0 * bar_w, 0.0, 2.0 * bar_w)
        for sign in (-1.0, 1.0):
            # Front/Back (-Y/+Y)
            y0, y1 = (hw, hw + proj) if sign > 0 else (-hw - proj, -hw)
            append_box(verts, faces, -trig_half, trig_half, y0, y1, z_cap, z0 + h)
            for bc in bar_centers:
                append_box(verts, faces, bc - 0.55 * bar_w, bc + 0.55 * bar_w, y0, y1, z0, z_cap)
            # Flanking phiale medallions in the adjacent metope bays
            for mx in (-0.82 * m, 0.82 * m):
                my0, my1 = (hw, hw + 0.07 * m) if sign > 0 else (-hw - 0.07 * m, -hw)
                append_cylinder_axis_y(
                    verts, faces, mx, z0 + 0.48 * h, 0.18 * m, 0.14 * m, my0, my1, segments=12
                )
            # Left/Right (-X/+X)
            x0, x1 = (hw, hw + proj) if sign > 0 else (-hw - proj, -hw)
            append_box(verts, faces, x0, x1, -trig_half, trig_half, z_cap, z0 + h)
            for bc in bar_centers:
                append_box(verts, faces, x0, x1, bc - 0.55 * bar_w, bc + 0.55 * bar_w, z0, z_cap)
    elif slug == "ionic":
        # Subtle convex/pulvinated classical Ionic frieze
        prof = [
            (1.04, 0.00), (1.09, 0.25), (1.11, 0.50), (1.09, 0.75), (1.04, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
    else:
        hw = 1.04 * m
        append_box(verts, faces, -hw, hw, -hw, hw, z0, z0 + h)
    return verts, faces


def _append_perimeter_blocks(
    verts: list[Vec3],
    faces: list[Tri],
    *,
    inner_hw: float,
    proj: float,
    z0: float,
    z1: float,
    block_w: float,
    count_per_side: int,
    span_hw: float,
) -> None:
    """Append evenly spaced watertight dentils, mutules, or modillions along all 4 cornice sides."""
    if count_per_side <= 1:
        offsets = [0.0]
    else:
        step = (2.0 * span_hw) / (count_per_side - 1)
        offsets = [-span_hw + i * step for i in range(count_per_side)]
    bw = 0.5 * block_w
    for pos in offsets:
        # Front (-Y) and Back (+Y)
        append_box(verts, faces, pos - bw, pos + bw, -inner_hw - proj, -inner_hw, z0, z1)
        append_box(verts, faces, pos - bw, pos + bw, inner_hw, inner_hw + proj, z0, z1)
        # Left (-X) and Right (+X)
        append_box(verts, faces, -inner_hw - proj, -inner_hw, pos - bw, pos + bw, z0, z1)
        append_box(verts, faces, inner_hw, inner_hw + proj, pos - bw, pos + bw, z0, z1)


def _build_cornice(slug: str, z0: float, h: float, m: float) -> tuple[list[Vec3], list[Tri]]:
    verts: list[Vec3] = []
    faces: list[Tri] = []
    if slug == "tuscan":
        # Bold bed cyma + deep projecting flat corona + crowning ovolo
        prof = [
            (1.06, 0.00), (1.20, 0.14), (1.30, 0.28),
            (1.88, 0.34), (1.88, 0.64),
            (1.94, 0.72), (2.08, 0.86), (2.14, 0.96), (2.14, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
    elif slug == "doric":
        # Bed ovolo + 3D projecting Mutules + deep corona + crowning cyma recta
        prof = [
            (1.08, 0.00), (1.24, 0.14), (1.32, 0.26),
            (1.92, 0.44), (1.92, 0.68),
            (2.04, 0.76), (2.16, 0.86), (2.28, 0.96), (2.28, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
        _append_perimeter_blocks(
            verts,
            faces,
            inner_hw=1.30 * m,
            proj=0.52 * m,
            z0=z0 + 0.26 * h,
            z1=z0 + 0.43 * h,
            block_w=0.46 * m,
            count_per_side=3,
            span_hw=1.18 * m,
        )
    elif slug == "ionic":
        # Bed cyma + 3D Dentil course + ovolo + deep corona + cyma recta
        prof = [
            (1.08, 0.00), (1.24, 0.12), (1.28, 0.30),
            (1.44, 0.40), (1.96, 0.46), (1.96, 0.70),
            (2.10, 0.80), (2.24, 0.90), (2.34, 0.96), (2.34, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
        _append_perimeter_blocks(
            verts,
            faces,
            inner_hw=1.26 * m,
            proj=0.18 * m,
            z0=z0 + 0.14 * h,
            z1=z0 + 0.30 * h,
            block_w=0.16 * m,
            count_per_side=9,
            span_hw=1.18 * m,
        )
    elif slug == "corinthian":
        # Bed cyma + 3D Dentils + ovolo + 3D stepped Modillion brackets + deep corona + cyma recta
        prof = [
            (1.08, 0.00), (1.24, 0.10), (1.26, 0.24),
            (1.44, 0.34), (1.46, 0.56),
            (2.14, 0.58), (2.14, 0.74),
            (2.26, 0.82), (2.40, 0.92), (2.52, 0.97), (2.52, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
        # Lower 3D dentils
        _append_perimeter_blocks(
            verts,
            faces,
            inner_hw=1.24 * m,
            proj=0.16 * m,
            z0=z0 + 0.11 * h,
            z1=z0 + 0.23 * h,
            block_w=0.14 * m,
            count_per_side=11,
            span_hw=1.20 * m,
        )
        # Upper 3D S-scroll stepped Modillions supporting the deep corona soffit
        _append_perimeter_blocks(
            verts,
            faces,
            inner_hw=1.44 * m,
            proj=0.58 * m,
            z0=z0 + 0.36 * h,
            z1=z0 + 0.56 * h,
            block_w=0.26 * m,
            count_per_side=5,
            span_hw=1.34 * m,
        )
    else:
        # Composite: bed + bold double-stepped Console Modillion brackets + deep corona + cyma recta
        prof = [
            (1.08, 0.00), (1.28, 0.14), (1.36, 0.52),
            (2.12, 0.56), (2.12, 0.74),
            (2.26, 0.82), (2.42, 0.92), (2.52, 0.97), (2.52, 1.00),
        ]
        append_molded_square(verts, faces, _scale_profile(prof, z0, h, m))
        _append_perimeter_blocks(
            verts,
            faces,
            inner_hw=1.34 * m,
            proj=0.38 * m,
            z0=z0 + 0.16 * h,
            z1=z0 + 0.34 * h,
            block_w=0.32 * m,
            count_per_side=5,
            span_hw=1.24 * m,
        )
        _append_perimeter_blocks(
            verts,
            faces,
            inner_hw=1.34 * m,
            proj=0.66 * m,
            z0=z0 + 0.34 * h,
            z1=z0 + 0.54 * h,
            block_w=0.32 * m,
            count_per_side=5,
            span_hw=1.24 * m,
        )
    return verts, faces


def build_order_components_3d(
    order_slug: str = "corinthian",
    module_mm: Fraction = Fraction(300, 1),
) -> tuple[ComponentMesh3D, ...]:
    """Build all 9 distinct watertight 3D architectural components for a Vignola classical order.

    Args:
        order_slug: Order key in :data:`VIGNOLA_ORDERS`.
        module_mm: Lower shaft radius ``M`` in millimeters (default ``300 mm``).

    Returns:
        Ordered tuple of 9 :class:`ComponentMesh3D` solids stacked cleanly along ``+Z``.
    """
    spec = VIGNOLA_ORDERS[order_slug]
    m = float(module_mm) / 1000.0
    ped_base_m, ped_corn_m = _PEDESTAL_SPLITS[order_slug]
    ped_dado_m = spec.pedestal_m - ped_base_m - ped_corn_m

    heights_m: list[tuple[str, Fraction]] = [
        ("pedestal_base", ped_base_m),
        ("pedestal_dado", ped_dado_m),
        ("pedestal_cornice", ped_corn_m),
        ("column_base", spec.base_m),
        ("column_shaft", spec.shaft_m),
        ("column_capital", spec.capital_m),
        ("architrave", spec.architrave_m),
        ("frieze", spec.frieze_m),
        ("cornice", spec.cornice_m),
    ]

    z_cur_m = Fraction(0)
    components: list[ComponentMesh3D] = []
    for comp_name, h_m in heights_m:
        z0 = float(z_cur_m) * m
        h = float(h_m) * m
        if comp_name == "pedestal_base":
            verts, faces = _build_pedestal_base(order_slug, z0, h, m)
        elif comp_name == "pedestal_dado":
            verts, faces = _build_pedestal_dado(order_slug, z0, h, m)
        elif comp_name == "pedestal_cornice":
            verts, faces = _build_pedestal_cornice(order_slug, z0, h, m)
        elif comp_name == "column_base":
            verts, faces = _build_column_base(order_slug, z0, h, m)
        elif comp_name == "column_shaft":
            verts, faces = _build_column_shaft(spec, z0, m)
        elif comp_name == "column_capital":
            verts, faces = _build_column_capital(spec, z0, h, m)
        elif comp_name == "architrave":
            verts, faces = _build_architrave(order_slug, z0, h, m)
        elif comp_name == "frieze":
            verts, faces = _build_frieze(order_slug, z0, h, m)
        else:
            verts, faces = _build_cornice(order_slug, z0, h, m)

        title, it_name, ifc_cls, rgb = _COMPONENT_META[comp_name]
        components.append(
            ComponentMesh3D(
                order_slug=order_slug,
                name=comp_name,
                title=title,
                italian_name=it_name,
                ifc_class=ifc_cls,
                plate_ref=_PLATE_REFS[order_slug][comp_name],
                height_m=h_m,
                z_start_m=z_cur_m,
                z_end_m=z_cur_m + h_m,
                module_mm=module_mm,
                color_rgb=rgb,
                vertices=tuple(verts),
                faces=tuple(faces),
            )
        )
        z_cur_m += h_m

    return tuple(components)


def build_order_mesh_3d(
    order_slug: str = "corinthian",
    module_mm: Fraction = Fraction(300, 1),
    radial_segments: int = 32,
) -> OrderMesh3D:
    """Build a complete watertight 3D Vignola classical order assembling all 9 components.

    Args:
        order_slug: Order slug in :data:`VIGNOLA_ORDERS`.
        module_mm: Lower shaft radius ``M`` in millimeters.
        radial_segments: Kept for backward-compatible signature; moldings use 32-segment precision.

    Returns:
        Watertight :class:`OrderMesh3D` instance containing all 9 named component groups.
    """
    _ = radial_segments
    comps = build_order_components_3d(order_slug=order_slug, module_mm=module_mm)
    all_verts: list[Vec3] = []
    all_faces: list[Tri] = []
    groups: dict[str, tuple[int, int]] = {}

    for comp in comps:
        v_off = len(all_verts)
        f_start = len(all_faces)
        all_verts.extend(comp.vertices)
        for a, b, c in comp.faces:
            all_faces.append((a + v_off, b + v_off, c + v_off))
        groups[comp.name] = (f_start, len(all_faces))

    return OrderMesh3D(
        order_slug=order_slug,
        module_mm=module_mm,
        vertices=tuple(all_verts),
        faces=tuple(all_faces),
        part_groups=groups,
        components=comps,
    )


def export_component_obj(comp: ComponentMesh3D) -> str:
    """Serialize a single :class:`ComponentMesh3D` to standalone Wavefront ``.obj`` text."""
    lines = [
        f"# Vignola (1562) {comp.order_slug.title()} — {comp.title} ({comp.italian_name})",
        f"# Plate: {comp.plate_ref} | Height: {comp.height_m} M ({comp.height_mm:.1f} mm)",
        f"# Vertices: {len(comp.vertices)} | Faces: {len(comp.faces)}",
        f"mtllib vignola_{comp.order_slug}.mtl",
        f"g {comp.order_slug}_{comp.name}",
        f"usemtl {comp.name}",
    ]
    for x, y, z in comp.vertices:
        lines.append(f"v {x:.5f} {y:.5f} {z:.5f}")
    for a, b, c in comp.faces:
        lines.append(f"f {a + 1} {b + 1} {c + 1}")
    return "\n".join(lines) + "\n"


def export_mtl(order_slug: str = "corinthian") -> str:
    """Generate a Wavefront ``.mtl`` material library for all 9 classical components."""
    lines = [f"# Vignola (1562) {order_slug.title()} Order Architectural Materials"]
    for name in COMPONENT_ORDER:
        r, g, b = _COMPONENT_META[name][3]
        lines.extend(
            [
                f"newmtl {name}",
                f"Ka {r * 0.25:.3f} {g * 0.25:.3f} {b * 0.25:.3f}",
                f"Kd {r:.3f} {g:.3f} {b:.3f}",
                "Ks 0.14 0.13 0.12",
                "Ns 32.0",
                "",
            ]
        )
    return "\n".join(lines)


def export_obj(mesh: OrderMesh3D) -> str:
    """Serialize a complete 9-component :class:`OrderMesh3D` to Wavefront ``.obj`` text."""
    lines = [
        f"# Vignola (1562) {mesh.order_slug.title()} Order (M = {mesh.module_mm} mm)",
        f"# Parts: {len(mesh.part_groups)} | Verts: {len(mesh.vertices)} | Tris: {len(mesh.faces)}",
        f"mtllib vignola_{mesh.order_slug}.mtl",
    ]
    for x, y, z in mesh.vertices:
        lines.append(f"v {x:.5f} {y:.5f} {z:.5f}")
    for group_name, (start, end) in mesh.part_groups.items():
        lines.append(f"g {mesh.order_slug}_{group_name}")
        lines.append(f"usemtl {group_name}")
        for a, b, c in mesh.faces[start:end]:
            lines.append(f"f {a + 1} {b + 1} {c + 1}")
    return "\n".join(lines) + "\n"


def _pack_component_webgl(
    comp: ComponentMesh3D,
    *,
    x_offset: float = 0.0,
    explode_index: int = 0,
) -> dict[str, Any]:
    """Pack one ComponentMesh3D into flat WebGL2 triangle & crease-edge arrays."""
    verts = [(v[0] + x_offset, v[1], v[2]) for v in comp.vertices]
    positions: list[float] = []
    normals: list[float] = []
    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]

    for a, b, c in comp.faces:
        va, vb, vc = verts[a], verts[b], verts[c]
        ux, uy, uz = vb[0] - va[0], vb[1] - va[1], vb[2] - va[2]
        vx, vy, vz = vc[0] - va[0], vc[1] - va[1], vc[2] - va[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = round(nx / mag, 4), round(ny / mag, 4), round(nz / mag, 4)
        for v in (va, vb, vc):
            positions.extend((round(v[0], 4), round(v[1], 4), round(v[2], 4)))
            normals.extend((nx, ny, nz))

    edges = compute_crease_edges(verts, comp.faces, angle_deg=30.0)
    return {
        "id": f"{comp.order_slug}_{comp.name}",
        "order": comp.order_slug,
        "name": comp.name,
        "title": comp.title,
        "italian_name": comp.italian_name,
        "plate_ref": comp.plate_ref,
        "ifc_class": comp.ifc_class,
        "height_m": str(comp.height_m),
        "height_mm": round(comp.height_mm, 1),
        "z_start_m": str(comp.z_start_m),
        "z_end_m": str(comp.z_end_m),
        "explode_step": explode_index,
        "color": [round(c, 3) for c in comp.color_rgb],
        "bounds": {
            "min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
            "max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
        },
        "triangle_count": len(comp.faces),
        "positions": positions,
        "normals": normals,
        "edges": edges,
    }


def export_webgl_scene_json(
    order_slug: str = "corinthian",
    module_mm: Fraction = Fraction(300, 1),
) -> dict[str, Any]:
    """Export a zero-dependency WebGL2 JSON bundle for all 9 components of one Vignola order."""
    spec = VIGNOLA_ORDERS[order_slug]
    comps = build_order_components_3d(order_slug=order_slug, module_mm=module_mm)
    packed = [_pack_component_webgl(c, explode_index=idx) for idx, c in enumerate(comps)]
    total_h = float(spec.total_m * module_mm) / 1000.0
    return {
        "schema": "phiarchitect.vignola.webgl2.v2",
        "mode": "single_order",
        "order": order_slug,
        "title": spec.title,
        "italian_title": spec.italian_title,
        "module_mm": float(module_mm),
        "total_height_m": round(total_h, 4),
        "total_modules": str(spec.total_m),
        "explode_unit_m": round(0.55 * float(module_mm) / 1000.0, 4),
        "components": packed,
    }


def export_five_orders_webgl_scene(
    module_mm: Fraction = Fraction(300, 1),
) -> dict[str, Any]:
    """Export a combined WebGL2 JSON scene placing all Five Orders side by side at equal M."""
    m = float(module_mm) / 1000.0
    spacing_x = 6.2 * m
    order_list = ("tuscan", "doric", "ionic", "corinthian", "composite")
    packed_all: list[dict[str, Any]] = []
    for o_idx, slug in enumerate(order_list):
        x_off = (o_idx - 2.0) * spacing_x
        comps = build_order_components_3d(order_slug=slug, module_mm=module_mm)
        for c_idx, comp in enumerate(comps):
            packed_all.append(_pack_component_webgl(comp, x_offset=x_off, explode_index=c_idx))
    max_h_m = float(VIGNOLA_ORDERS["corinthian"].total_m * module_mm) / 1000.0
    return {
        "schema": "phiarchitect.vignola.webgl2.v2",
        "mode": "five_orders_lineup",
        "order": "all",
        "title": "Vignola (1562) — All Five Classical Orders (45 Components)",
        "italian_title": "I Cinque Ordini d'Architettura",
        "module_mm": float(module_mm),
        "total_height_m": round(max_h_m, 4),
        "total_modules": "22 1/6 M – 32 M",
        "explode_unit_m": round(0.55 * m, 4),
        "components": packed_all,
    }


def export_ingetrazo_scene_spec(
    order_slug: str = "corinthian",
    module_mm: Fraction = Fraction(300, 1),
) -> dict[str, Any]:
    """Emit a deterministic IngeTrazo BIM / IFC descriptor covering all 9 components."""
    mesh = build_order_mesh_3d(order_slug=order_slug, module_mm=module_mm)
    unpaired, non_manifold = verify_watertight(mesh)
    spec = VIGNOLA_ORDERS[order_slug]
    assemblies = []
    for comp in mesh.components:
        cu, cn = verify_watertight(comp)
        assemblies.append(
            {
                "part": comp.name,
                "title": comp.title,
                "italian_name": comp.italian_name,
                "plate_ref": comp.plate_ref,
                "ifc_class": comp.ifc_class,
                "height_m": str(comp.height_m),
                "height_mm": round(comp.height_mm, 1),
                "z_start_m": str(comp.z_start_m),
                "z_end_m": str(comp.z_end_m),
                "vertices": len(comp.vertices),
                "faces": len(comp.faces),
                "watertight": cu == 0 and cn == 0,
            }
        )
    return {
        "schema": "phiarchitect.vignola.ingetrazo.v2",
        "canon": "Vignola (1562) Regola delli cinque ordini d'architettura",
        "order": order_slug,
        "module_mm": str(module_mm),
        "total_height_mm": float(spec.total_m * module_mm),
        "mesh_metrics": {
            "components": len(mesh.components),
            "vertices": len(mesh.vertices),
            "faces": len(mesh.faces),
            "unpaired_edges": unpaired,
            "non_manifold_edges": non_manifold,
            "watertight": unpaired == 0 and non_manifold == 0,
        },
        "ifc_assemblies": assemblies,
    }


def export_freecad_profile_spec(
    order_slug: str = "corinthian",
    module_mm: Fraction = Fraction(300, 1),
) -> dict[str, Any]:
    """Emit exact rational revolve/extrude coordinates consumable by ``phi-WORKS/maker`` FreeCAD."""
    spec = VIGNOLA_ORDERS[order_slug]
    stations = entasis_profile(order_slug, samples=16)
    comps = build_order_components_3d(order_slug=order_slug, module_mm=module_mm)
    return {
        "schema": "phiarchitect.vignola.freecad_maker.v2",
        "order": order_slug,
        "module_mm": float(module_mm),
        "flutes": 0 if order_slug == "tuscan" else (20 if order_slug == "doric" else 24),
        "revolve_shaft_rz_mm": [
            [float(r * module_mm), float(z * module_mm)] for r, z in stations
        ],
        "component_elevations_mm": [
            {
                "part": c.name,
                "z_start_mm": round(float(c.z_start_m * module_mm), 2),
                "z_end_mm": round(float(c.z_end_m * module_mm), 2),
                "height_mm": round(c.height_mm, 2),
            }
            for c in comps
        ],
        "total_height_mm": float(spec.total_m * module_mm),
    }
