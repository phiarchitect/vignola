"""Watertight 3D parametric solid models for Vignola's Five Orders (IngeTrazo & FreeCAD)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from .geometry_2d import VIGNOLA_ORDERS, entasis_profile

__all__ = [
    "OrderMesh3D",
    "build_order_mesh_3d",
    "export_freecad_profile_spec",
    "export_ingetrazo_scene_spec",
    "export_obj",
    "verify_watertight",
]


@dataclass(frozen=True, slots=True)
class OrderMesh3D:
    """Closed 2-manifold 3D mesh of a complete classical order (pedestal + column + entablature)."""

    order_slug: str
    module_mm: Fraction
    vertices: tuple[tuple[float, float, float], ...]
    faces: tuple[tuple[int, int, int], ...]
    part_groups: dict[str, tuple[int, int]]


def _append_box(
    verts: list[tuple[float, float, float]],
    faces: list[tuple[int, int, int]],
    half_x: float,
    half_y: float,
    z0: float,
    z1: float,
) -> None:
    """Append a watertight outward-oriented rectangular prism (8 vertices, 12 triangles)."""
    base = len(verts)
    verts.extend(
        [
            (-half_x, -half_y, z0),
            (half_x, -half_y, z0),
            (half_x, half_y, z0),
            (-half_x, half_y, z0),
            (-half_x, -half_y, z1),
            (half_x, -half_y, z1),
            (half_x, half_y, z1),
            (-half_x, half_y, z1),
        ]
    )
    # Outward counter-clockwise triangle winding
    local_tris = (
        (0, 2, 1), (0, 3, 2),  # bottom (-Z)
        (4, 5, 6), (4, 6, 7),  # top (+Z)
        (0, 1, 5), (0, 5, 4),  # front (-Y)
        (1, 2, 6), (1, 6, 5),  # right (+X)
        (2, 3, 7), (2, 7, 6),  # back (+Y)
        (3, 0, 4), (3, 4, 7),  # left (-X)
    )
    for a, b, c in local_tris:
        faces.append((base + a, base + b, base + c))


def _append_revolved_solid(
    verts: list[tuple[float, float, float]],
    faces: list[tuple[int, int, int]],
    profile_rz: list[tuple[float, float]],
    segments: int = 24,
) -> None:
    """Append a watertight closed solid of revolution with capped bottom & top poles."""
    bot_pole = len(verts)
    verts.append((0.0, 0.0, profile_rz[0][1]))
    ring_starts: list[int] = []
    for radius, z_val in profile_rz:
        ring_starts.append(len(verts))
        for k in range(segments):
            theta = (2.0 * math.pi * k) / segments
            verts.append((radius * math.cos(theta), radius * math.sin(theta), z_val))
    top_pole = len(verts)
    verts.append((0.0, 0.0, profile_rz[-1][1]))

    # Bottom cap (outward -Z)
    r0 = ring_starts[0]
    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((bot_pole, r0 + kn, r0 + k))

    # Side quads split into outward triangles
    for idx in range(len(ring_starts) - 1):
        ra = ring_starts[idx]
        rb = ring_starts[idx + 1]
        for k in range(segments):
            kn = (k + 1) % segments
            faces.append((ra + k, ra + kn, rb + kn))
            faces.append((ra + k, rb + kn, rb + k))

    # Top cap (outward +Z)
    rt = ring_starts[-1]
    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((top_pole, rt + k, rt + kn))


def verify_watertight(mesh: OrderMesh3D) -> tuple[int, int]:
    """Verify exact 2-manifold watertightness by counting directed half-edges.

    A closed oriented manifold mesh has ``unpaired_edges == 0`` (every directed half-edge
    ``(u, v)`` appears once and is paired with exactly one opposite twin ``(v, u)``).

    Args:
        mesh: Built :class:`OrderMesh3D` solid.

    Returns:
        ``(unpaired_edge_count, non_manifold_edge_count)`` — ``(0, 0)`` certifies watertightness.
    """
    counts: dict[tuple[int, int], int] = {}
    for a, b, c in mesh.faces:
        for u, v in ((a, b), (b, c), (c, a)):
            counts[(u, v)] = counts.get((u, v), 0) + 1
    non_manifold = sum(1 for val in counts.values() if val > 1)
    unpaired = sum(1 for (u, v) in counts if counts.get((v, u), 0) != 1)
    return (unpaired, non_manifold)


def build_order_mesh_3d(
    order_slug: str = "corinthian",
    module_mm: Fraction = Fraction(300, 1),
    radial_segments: int = 24,
) -> OrderMesh3D:
    """Build a watertight 3D solid mesh of a complete Vignola classical order (in meters).

    Constructs five closed manifold sub-solids stacked along ``+Z``:
    pedestal (square stepped), Attic/Tuscan column base (plinth + revolved torus),
    entasis shaft (revolved exact Vignola curve), capital (revolved bell + square abacus),
    and entablature (architrave + frieze + projecting cornice).

    Args:
        order_slug: Order slug in :data:`VIGNOLA_ORDERS`.
        module_mm: Lower shaft radius ``M`` in millimeters.
        radial_segments: Circumferential facets on revolved solids (default ``24``).

    Returns:
        Watertight :class:`OrderMesh3D` instance (guaranteed ``unpaired == 0``).
    """
    spec = VIGNOLA_ORDERS[order_slug]
    m_meters = float(module_mm) / 1000.0
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    groups: dict[str, tuple[int, int]] = {}

    z = 0.0
    # 1. Pedestal (plinth, dado, cap)
    f0 = len(faces)
    ped_h = float(spec.pedestal_m) * m_meters
    _append_box(verts, faces, 1.55 * m_meters, 1.55 * m_meters, z, z + 0.18 * ped_h)
    _append_box(verts, faces, 1.35 * m_meters, 1.35 * m_meters, z + 0.18 * ped_h, z + 0.84 * ped_h)
    _append_box(verts, faces, 1.58 * m_meters, 1.58 * m_meters, z + 0.84 * ped_h, z + ped_h)
    groups["pedestal"] = (f0, len(faces))
    z += ped_h

    # 2. Column base (square plinth + revolved torus/scotia)
    f0 = len(faces)
    base_h = float(spec.base_m) * m_meters
    _append_box(verts, faces, 1.33 * m_meters, 1.33 * m_meters, z, z + 0.36 * base_h)
    base_profile = [
        (1.26 * m_meters, z + 0.36 * base_h),
        (1.30 * m_meters, z + 0.52 * base_h),
        (1.12 * m_meters, z + 0.72 * base_h),
        (1.18 * m_meters, z + 0.88 * base_h),
        (1.02 * m_meters, z + base_h),
    ]
    _append_revolved_solid(verts, faces, base_profile, segments=radial_segments)
    groups["base"] = (f0, len(faces))
    z += base_h

    # 3. Entasis shaft (exact Vignola lower-1/3 cylinder + upper-2/3 rational curve)
    f0 = len(faces)
    stations = entasis_profile(order_slug, samples=12)
    shaft_profile = [(float(r) * m_meters, z + float(h_m) * m_meters) for r, h_m in stations]
    _append_revolved_solid(verts, faces, shaft_profile, segments=radial_segments)
    groups["shaft"] = (f0, len(faces))
    z += float(spec.shaft_m) * m_meters

    # 4. Capital (revolved echinus/bell + square abacus)
    f0 = len(faces)
    cap_h = float(spec.capital_m) * m_meters
    r_top = float(spec.upper_radius_m) * m_meters
    cap_profile = [
        (r_top, z),
        (r_top * 1.12, z + 0.14 * cap_h),
        (r_top * 1.36, z + 0.68 * cap_h),
        (r_top * 1.48, z + 0.82 * cap_h),
    ]
    _append_revolved_solid(verts, faces, cap_profile, segments=radial_segments)
    _append_box(verts, faces, 1.42 * m_meters, 1.42 * m_meters, z + 0.82 * cap_h, z + cap_h)
    groups["capital"] = (f0, len(faces))
    z += cap_h

    # 5. Entablature (architrave, frieze, projecting cornice)
    f0 = len(faces)
    arch_h = float(spec.architrave_m) * m_meters
    frieze_h = float(spec.frieze_m) * m_meters
    corn_h = float(spec.cornice_m) * m_meters
    _append_box(verts, faces, 1.45 * m_meters, 1.45 * m_meters, z, z + arch_h)
    z += arch_h
    _append_box(verts, faces, 1.40 * m_meters, 1.40 * m_meters, z, z + frieze_h)
    z += frieze_h
    _append_box(verts, faces, 1.92 * m_meters, 1.92 * m_meters, z, z + corn_h)
    groups["entablature"] = (f0, len(faces))

    return OrderMesh3D(
        order_slug=order_slug,
        module_mm=module_mm,
        vertices=tuple(verts),
        faces=tuple(faces),
        part_groups=groups,
    )


def export_obj(mesh: OrderMesh3D) -> str:
    """Serialize an :class:`OrderMesh3D` to Wavefront ``.obj`` text with named groups.

    Args:
        mesh: Built 3D order mesh.

    Returns:
        Wavefront OBJ string.
    """
    lines = [
        f"# Vignola (1562) {mesh.order_slug.title()} Order (M = {mesh.module_mm} mm)",
        f"# Vertices: {len(mesh.vertices)} | Faces: {len(mesh.faces)}",
    ]
    for x, y, z in mesh.vertices:
        lines.append(f"v {x:.6f} {y:.6f} {z:.6f}")
    for group_name, (start, end) in mesh.part_groups.items():
        lines.append(f"g {mesh.order_slug}_{group_name}")
        for a, b, c in mesh.faces[start:end]:
            lines.append(f"f {a + 1} {b + 1} {c + 1}")
    return "\n".join(lines) + "\n"


def export_ingetrazo_scene_spec(
    order_slug: str = "corinthian",
    module_mm: Fraction = Fraction(300, 1),
) -> dict[str, Any]:
    """Emit a deterministic IngeTrazo BIM / IFC & WebGL2 scene descriptor.

    Args:
        order_slug: Order slug in :data:`VIGNOLA_ORDERS`.
        module_mm: Lower shaft radius ``M`` in millimeters.

    Returns:
        JSON-serializable IngeTrazo/IFC assembly descriptor with manifold verification metrics.
    """
    mesh = build_order_mesh_3d(order_slug=order_slug, module_mm=module_mm)
    unpaired, non_manifold = verify_watertight(mesh)
    spec = VIGNOLA_ORDERS[order_slug]
    return {
        "schema": "phiarchitect.vignola.ingetrazo.v1",
        "canon": "Vignola (1562) Regola delli cinque ordini d'architettura",
        "order": order_slug,
        "module_mm": str(module_mm),
        "total_height_mm": float(spec.total_m * module_mm),
        "mesh_metrics": {
            "vertices": len(mesh.vertices),
            "faces": len(mesh.faces),
            "unpaired_edges": unpaired,
            "non_manifold_edges": non_manifold,
            "watertight": unpaired == 0 and non_manifold == 0,
        },
        "ifc_assemblies": [
            {"part": "pedestal", "ifc_class": "IfcFooting", "height_m": str(spec.pedestal_m)},
            {"part": "base", "ifc_class": "IfcColumn", "height_m": str(spec.base_m)},
            {"part": "shaft", "ifc_class": "IfcColumn", "height_m": str(spec.shaft_m)},
            {"part": "capital", "ifc_class": "IfcColumn", "height_m": str(spec.capital_m)},
            {"part": "entablature", "ifc_class": "IfcBeam", "height_m": str(spec.entablature_m)},
        ],
    }


def export_freecad_profile_spec(
    order_slug: str = "corinthian",
    module_mm: Fraction = Fraction(300, 1),
) -> dict[str, Any]:
    """Emit exact rational revolve/extrude coordinates consumable by ``phi-WORKS/maker`` FreeCAD.

    Args:
        order_slug: Order slug in :data:`VIGNOLA_ORDERS`.
        module_mm: Lower shaft radius ``M`` in millimeters.

    Returns:
        JSON-serializable parametric FreeCAD profile specification in millimeters.
    """
    spec = VIGNOLA_ORDERS[order_slug]
    stations = entasis_profile(order_slug, samples=12)
    return {
        "schema": "phiarchitect.vignola.freecad_maker.v1",
        "order": order_slug,
        "module_mm": float(module_mm),
        "revolve_shaft_rz_mm": [
            [float(r * module_mm), float(z * module_mm)] for r, z in stations
        ],
        "abacus_half_width_mm": float(Fraction(142, 100) * module_mm),
        "cornice_projection_mm": float(Fraction(192, 100) * module_mm),
        "total_height_mm": float(spec.total_m * module_mm),
    }
