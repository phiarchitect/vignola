"""Watertight 2-manifold 3D architectural modeling primitives for classical orders.

Every primitive appends closed, outward-oriented triangle geometry certified by
:func:`verify_watertight` (zero unpaired directed half-edges, zero non-manifold edges).
All coordinate conventions follow IngeTrazo & FreeCAD: ``+Z`` up, right-handed meters.
"""

from __future__ import annotations

import math

__all__ = [
    "Vec3",
    "Tri",
    "append_box",
    "append_concave_abacus",
    "append_curved_acanthus_leaf",
    "append_cylinder_axis_y",
    "append_extruded_polygon_y",
    "append_extruded_polygon_z",
    "append_fluted_shaft",
    "append_molded_square",
    "append_revolved_solid",
    "append_volute_scroll",
    "compute_crease_edges",
    "verify_watertight",
]

Vec3 = tuple[float, float, float]
Tri = tuple[int, int, int]


def verify_watertight(
    vertices: tuple[Vec3, ...] | list[Vec3],
    faces: tuple[Tri, ...] | list[Tri],
) -> tuple[int, int]:
    """Verify exact closed 2-manifold watertightness by directed half-edge pairing.

    Args:
        vertices: Sequence of 3D vertex coordinates (kept for index bounds validation).
        faces: Sequence of counter-clockwise outward triangle vertex-index triples.

    Returns:
        ``(unpaired_edges, non_manifold_edges)`` — ``(0, 0)`` certifies strict watertightness.
    """
    n_verts = len(vertices)
    counts: dict[tuple[int, int], int] = {}
    for a, b, c in faces:
        if not (0 <= a < n_verts and 0 <= b < n_verts and 0 <= c < n_verts):
            return (len(faces), len(faces))
        for u, v in ((a, b), (b, c), (c, a)):
            counts[(u, v)] = counts.get((u, v), 0) + 1
    non_manifold = sum(1 for val in counts.values() if val > 1)
    unpaired = sum(1 for (u, v), val in counts.items() if counts.get((v, u), 0) != val)
    return (unpaired, non_manifold)


def append_box(
    verts: list[Vec3],
    faces: list[Tri],
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
) -> None:
    """Append a watertight outward-oriented axis-aligned box prism (8 verts, 12 tris)."""
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if z1 < z0:
        z0, z1 = z1, z0
    base = len(verts)
    verts.extend(
        [
            (x0, y0, z0),
            (x1, y0, z0),
            (x1, y1, z0),
            (x0, y1, z0),
            (x0, y0, z1),
            (x1, y0, z1),
            (x1, y1, z1),
            (x0, y1, z1),
        ]
    )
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


def _append_stacked_rings(
    verts: list[Vec3],
    faces: list[Tri],
    rings: list[list[Vec3]],
    bot_center: Vec3,
    top_center: Vec3,
) -> None:
    """Connect stacked closed polygon rings of equal length with capped bottom & top poles."""
    n = len(rings[0])
    bot_pole = len(verts)
    verts.append(bot_center)
    ring_starts: list[int] = []
    for ring in rings:
        ring_starts.append(len(verts))
        verts.extend(ring)
    top_pole = len(verts)
    verts.append(top_center)

    # Bottom cap (-Z)
    r0 = ring_starts[0]
    for k in range(n):
        kn = (k + 1) % n
        faces.append((bot_pole, r0 + kn, r0 + k))

    # Side strip quads split into outward triangles
    for idx in range(len(ring_starts) - 1):
        ra = ring_starts[idx]
        rb = ring_starts[idx + 1]
        for k in range(n):
            kn = (k + 1) % n
            faces.append((ra + k, ra + kn, rb + kn))
            faces.append((ra + k, rb + kn, rb + k))

    # Top cap (+Z)
    rt = ring_starts[-1]
    for k in range(n):
        kn = (k + 1) % n
        faces.append((top_pole, rt + k, rt + kn))


def append_molded_square(
    verts: list[Vec3],
    faces: list[Tri],
    profile_hz: list[tuple[float, float]],
    *,
    cx: float = 0.0,
    cy: float = 0.0,
    aspect_y: float = 1.0,
) -> None:
    """Append a watertight mitered 4-sided square molding solid (pedestals, cornices, caps).

    Args:
        verts: Vertex accumulator list.
        faces: Triangle accumulator list.
        profile_hz: Bottom-to-top sequence of ``(half_width_x, z)`` molding stations.
        cx: Center X offset.
        cy: Center Y offset.
        aspect_y: Ratio ``half_width_y / half_width_x`` (default ``1.0`` for square plan).
    """
    rings: list[list[Vec3]] = []
    for hw, z in profile_hz:
        hy = hw * aspect_y
        rings.append(
            [
                (cx - hw, cy - hy, z),
                (cx + hw, cy - hy, z),
                (cx + hw, cy + hy, z),
                (cx - hw, cy + hy, z),
            ]
        )
    _append_stacked_rings(
        verts,
        faces,
        rings,
        (cx, cy, profile_hz[0][1]),
        (cx, cy, profile_hz[-1][1]),
    )


def append_concave_abacus(
    verts: list[Vec3],
    faces: list[Tri],
    profile_hz: list[tuple[float, float]],
    *,
    concavity: float = 0.16,
    corner_clip: float = 0.07,
    samples_per_side: int = 8,
    cx: float = 0.0,
    cy: float = 0.0,
) -> None:
    """Append a watertight Corinthian/Composite concave-sided molded abacus with clipped tips."""

    def _ring_xy(hw: float) -> list[tuple[float, float]]:
        pts: list[tuple[float, float]] = []
        c = hw * (1.0 - corner_clip)
        inward = hw * concavity
        # 4 curved sides in CCW order, each starting/ending at clipped corners
        # Bottom (-Y), Right (+X), Top (+Y), Left (-X)
        sides = [
            ((-c, -hw), (c, -hw), (0.0, inward)),
            ((hw, -c), (hw, c), (-inward, 0.0)),
            ((c, hw), (-c, hw), (0.0, -inward)),
            ((-hw, c), (-hw, -c), (inward, 0.0)),
        ]
        for (ax, ay), (bx, by), (dx, dy) in sides:
            for k in range(samples_per_side + 1):
                t = k / samples_per_side
                bulge = 4.0 * t * (1.0 - t)
                px = ax + (bx - ax) * t + dx * bulge
                py = ay + (by - ay) * t + dy * bulge
                pts.append((cx + px, cy + py))
        return pts

    rings = [[(x, y, z) for x, y in _ring_xy(hw)] for hw, z in profile_hz]
    _append_stacked_rings(
        verts,
        faces,
        rings,
        (cx, cy, profile_hz[0][1]),
        (cx, cy, profile_hz[-1][1]),
    )


def append_revolved_solid(
    verts: list[Vec3],
    faces: list[Tri],
    profile_rz: list[tuple[float, float]],
    *,
    segments: int = 32,
    cx: float = 0.0,
    cy: float = 0.0,
) -> None:
    """Append a watertight solid of revolution around vertical axis ``(cx, cy)``."""
    rings: list[list[Vec3]] = []
    for radius, z_val in profile_rz:
        ring: list[Vec3] = []
        for k in range(segments):
            th = (2.0 * math.pi * k) / segments
            ring.append((cx + radius * math.cos(th), cy + radius * math.sin(th), z_val))
        rings.append(ring)
    _append_stacked_rings(
        verts,
        faces,
        rings,
        (cx, cy, profile_rz[0][1]),
        (cx, cy, profile_rz[-1][1]),
    )


def append_fluted_shaft(
    verts: list[Vec3],
    faces: list[Tri],
    stations_rz: list[tuple[float, float]],
    *,
    flute_count: int = 24,
    sharp_arris: bool = False,
    flute_depth_ratio: float = 0.065,
    steps_per_flute: int = 4,
    z_flute_start: float | None = None,
    z_flute_end: float | None = None,
) -> None:
    """Append a watertight 3D fluted entasis column shaft (20 Doric or 24 Ionic/Corinthian).

    Transitions smoothly from circular lower apophyge into concave flutes and back into the
    upper necking/astragal band so every ring maintains identical topology and watertightness.

    Args:
        verts: Vertex accumulator list.
        faces: Triangle accumulator list.
        stations_rz: Bottom-to-top ``(radius, z)`` shaft profile stations.
        flute_count: Number of flutes (``0`` smooth, ``20`` Doric, ``24`` Ionic/Corinthian).
        sharp_arris: When True, concave flutes meet at sharp Doric arrises; when False,
            semicircular flutes are separated by flat classical fillets (*listelli*).
        flute_depth_ratio: Maximum flute radial cut depth as a fraction of local shaft radius.
        steps_per_flute: Angular subdivisions per flute channel.
        z_flute_start: Z elevation where flutes begin (defaults to 4% above shaft base).
        z_flute_end: Z elevation where flutes terminate (defaults to 4% below shaft top).
    """
    if flute_count <= 0:
        append_revolved_solid(verts, faces, stations_rz, segments=32)
        return

    z_min = stations_rz[0][1]
    z_max = stations_rz[-1][1]
    span = max(z_max - z_min, 1e-6)
    zf0 = z_flute_start if z_flute_start is not None else z_min + 0.035 * span
    zf1 = z_flute_end if z_flute_end is not None else z_max - 0.045 * span
    ramp = 0.02 * span

    n_seg = flute_count * steps_per_flute
    rings: list[list[Vec3]] = []
    for radius, z_val in stations_rz:
        # Smooth axial envelope so flute ends scoop cleanly (apophyge) into circular collars
        if z_val <= zf0 or z_val >= zf1:
            env = 0.0
        else:
            env_lo = min(1.0, (z_val - zf0) / max(ramp, 1e-6))
            env_hi = min(1.0, (zf1 - z_val) / max(ramp, 1e-6))
            env = math.sin(0.5 * math.pi * min(env_lo, env_hi))
        ring: list[Vec3] = []
        for k in range(n_seg):
            th = (2.0 * math.pi * k) / n_seg
            u = (k % steps_per_flute) / steps_per_flute  # [0, 1) within one flute period
            if sharp_arris:
                # Sharp Doric arris at u=0, circular scoop centered at u=0.5
                groove = math.sin(math.pi * u)
            else:
                # Flat classical fillet around u=0..0.18, semicircular channel over 0.18..1.0
                if u < 0.22:
                    groove = 0.0
                else:
                    v = (u - 0.22) / 0.78
                    groove = math.sin(math.pi * v)
            r_local = radius * (1.0 - env * flute_depth_ratio * groove)
            ring.append((r_local * math.cos(th), r_local * math.sin(th), z_val))
        rings.append(ring)

    _append_stacked_rings(
        verts,
        faces,
        rings,
        (0.0, 0.0, z_min),
        (0.0, 0.0, z_max),
    )


def append_extruded_polygon_z(
    verts: list[Vec3],
    faces: list[Tri],
    poly_xy: list[tuple[float, float]],
    z0: float,
    z1: float,
) -> None:
    """Append a watertight prism extruding a star-shaped CCW polygon along ``+Z``."""
    if z1 < z0:
        z0, z1 = z1, z0
    cx = sum(x for x, _ in poly_xy) / len(poly_xy)
    cy = sum(y for _, y in poly_xy) / len(poly_xy)
    rings = [
        [(x, y, z0) for x, y in poly_xy],
        [(x, y, z1) for x, y in poly_xy],
    ]
    _append_stacked_rings(verts, faces, rings, (cx, cy, z0), (cx, cy, z1))


def append_extruded_polygon_y(
    verts: list[Vec3],
    faces: list[Tri],
    poly_xz: list[tuple[float, float]],
    y0: float,
    y1: float,
) -> None:
    """Append a watertight prism extruding a CCW ``(x, z)`` polygon along ``+Y``."""
    if y1 < y0:
        y0, y1 = y1, y0
    n = len(poly_xz)
    cx = sum(x for x, _ in poly_xz) / n
    cz = sum(z for _, z in poly_xz) / n

    front_pole = len(verts)
    verts.append((cx, y0, cz))
    r_front = len(verts)
    for x, z in poly_xz:
        verts.append((x, y0, z))
    r_back = len(verts)
    for x, z in poly_xz:
        verts.append((x, y1, z))
    back_pole = len(verts)
    verts.append((cx, y1, cz))

    # Front face (-Y outward normal: CCW in (x, z) viewed from -Y has outward -Y!)
    for k in range(n):
        kn = (k + 1) % n
        faces.append((front_pole, r_front + k, r_front + kn))
    # Side walls (extruding +Y)
    for k in range(n):
        kn = (k + 1) % n
        faces.append((r_front + k, r_back + k, r_back + kn))
        faces.append((r_front + k, r_back + kn, r_front + kn))
    # Back face (+Y outward normal)
    for k in range(n):
        kn = (k + 1) % n
        faces.append((back_pole, r_back + kn, r_back + k))


def append_cylinder_axis_y(
    verts: list[Vec3],
    faces: list[Tri],
    cx: float,
    cz: float,
    r0: float,
    r1: float,
    y0: float,
    y1: float,
    *,
    segments: int = 18,
) -> None:
    """Append a watertight horizontal frustum/cylinder along the Y axis (bolsters, medallions)."""
    if y1 < y0:
        y0, y1 = y1, y0
        r0, r1 = r1, r0
    front_pole = len(verts)
    verts.append((cx, y0, cz))
    rf = len(verts)
    for k in range(segments):
        th = (2.0 * math.pi * k) / segments
        verts.append((cx + r0 * math.cos(th), y0, cz + r0 * math.sin(th)))
    rb = len(verts)
    for k in range(segments):
        th = (2.0 * math.pi * k) / segments
        verts.append((cx + r1 * math.cos(th), y1, cz + r1 * math.sin(th)))
    back_pole = len(verts)
    verts.append((cx, y1, cz))

    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((front_pole, rf + k, rf + kn))
    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((rf + k, rb + k, rb + kn))
        faces.append((rf + k, rb + kn, rf + kn))
    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((back_pole, rb + kn, rb + k))


def append_volute_scroll(
    verts: list[Vec3],
    faces: list[Tri],
    *,
    eye_x: float,
    eye_z: float,
    y_front: float,
    y_back: float,
    outer_radius: float,
    side_sign: float = 1.0,
    segments: int = 24,
) -> None:
    """Append a watertight 3D stepped spiral Ionic/Composite volute disc + carved eye boss.

    Models Vignola Plate XX's decreasing-radius logarithmic scroll as a layered closed
    solid (outer spiral cushion + stepped inner spiral ring + projecting central eye *occhio*).
    """
    # Outer scroll body (slightly eccentric spiral profile matching Plate XX)
    outer_poly: list[tuple[float, float]] = []
    for k in range(segments):
        th = (2.0 * math.pi * k) / segments
        # Spiral modulation: slightly fuller toward outer cheek, tucked toward shaft
        r = outer_radius * (0.86 + 0.14 * math.cos(th - (0.35 * side_sign)))
        outer_poly.append((eye_x + r * math.cos(th), eye_z + r * math.sin(th)))
    append_extruded_polygon_y(verts, faces, outer_poly, y_front, y_back)

    # Raised spiral listel ring on both front (-Y) and back (+Y) faces
    relief = 0.08 * outer_radius
    for face_y0, face_y1 in ((y_front - relief, y_front), (y_back, y_back + relief)):
        ring_poly = [
            (
                eye_x + 0.60 * outer_radius * math.cos(2.0 * math.pi * k / 18),
                eye_z + 0.60 * outer_radius * math.sin(2.0 * math.pi * k / 18),
            )
            for k in range(18)
        ]
        append_extruded_polygon_y(verts, faces, ring_poly, face_y0, face_y1)
        # Central eye (occhio) boss
        eye_y0 = face_y0 - 0.6 * relief if face_y0 < y_front else face_y1
        eye_y1 = face_y0 if face_y0 < y_front else face_y1 + 0.6 * relief
        append_cylinder_axis_y(
            verts,
            faces,
            eye_x,
            eye_z,
            0.22 * outer_radius,
            0.22 * outer_radius,
            eye_y0,
            eye_y1,
            segments=12,
        )


def append_curved_acanthus_leaf(
    verts: list[Vec3],
    faces: list[Tri],
    *,
    angle_rad: float,
    r_inner: float,
    z0: float,
    leaf_h: float,
    half_width: float,
    thickness: float,
    curl_out: float,
) -> None:
    """Append a watertight 3D sculpted Corinthian/Composite acanthus leaf curving outward.

    Sweeps a closed 4-vertex rectangular leaf cross-section through 6 curved vertical stations
    from the calathus collar to a drooping overhanging scrolled tip.
    """
    ca = math.cos(angle_rad)
    sa = math.sin(angle_rad)
    tx = -sa
    ty = ca

    # 6 stations from base to overhanging curled leaf tip: (t_z, r_off, width_scale, thick_scale)
    stations = (
        (0.00, 0.00 * curl_out, 0.72, 1.00),
        (0.28, 0.18 * curl_out, 1.00, 0.95),
        (0.58, 0.42 * curl_out, 0.96, 0.85),
        (0.82, 0.78 * curl_out, 0.80, 0.72),
        (0.96, 1.05 * curl_out, 0.56, 0.58),
        (0.91, 1.18 * curl_out, 0.34, 0.42),  # Drooping overhanging acanthus tip!
    )

    rings: list[list[Vec3]] = []
    centers: list[Vec3] = []
    for tz, roff, wsc, thsc in stations:
        z = z0 + tz * leaf_h
        r_in = r_inner + roff
        r_out = r_in + thickness * thsc
        hw = half_width * wsc
        # CCW ring around +Z leaf stem axis: inner-left, outer-left, outer-right, inner-right
        p0 = (r_in * ca - hw * tx, r_in * sa - hw * ty, z)
        p1 = (r_out * ca - hw * tx, r_out * sa - hw * ty, z)
        p2 = (r_out * ca + hw * tx, r_out * sa + hw * ty, z)
        p3 = (r_in * ca + hw * tx, r_in * sa + hw * ty, z)
        # Note: verify outward orientation — (p1 - p0) is +radial, (p2 - p1) is +tangent (+CCW)
        # Cross product (+radial x +tangent) = +Z, so [p0, p1, p2, p3] is CCW around +Z!
        rings.append([p0, p1, p2, p3])
        r_mid = 0.5 * (r_in + r_out)
        centers.append((r_mid * ca, r_mid * sa, z))

    _append_stacked_rings(verts, faces, rings, centers[0], centers[-1])


def compute_crease_edges(
    vertices: tuple[Vec3, ...] | list[Vec3],
    faces: tuple[Tri, ...] | list[Tri],
    *,
    angle_deg: float = 28.0,
) -> list[float]:
    """Extract sharp architectural crease-edge line segments for WebGL2 wireframe/edge overlay.

    Args:
        vertices: Mesh vertex coordinates.
        faces: Mesh triangle index triples.
        angle_deg: Dihedral angle threshold in degrees above which an edge is drawn.

    Returns:
        Flat list ``[x0, y0, z0, x1, y1, z1, ...]`` of crease edge endpoints.
    """
    cos_thresh = math.cos(math.radians(angle_deg))
    edge_normals: dict[tuple[int, int], list[Vec3]] = {}

    for a, b, c in faces:
        va, vb, vc = vertices[a], vertices[b], vertices[c]
        ux, uy, uz = vb[0] - va[0], vb[1] - va[1], vb[2] - va[2]
        vx, vy, vz = vc[0] - va[0], vc[1] - va[1], vc[2] - va[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        mag = math.sqrt(nx * nx + ny * ny + nz * nz)
        if mag < 1e-12:
            continue
        nrm = (nx / mag, ny / mag, nz / mag)
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v) if u < v else (v, u)
            edge_normals.setdefault(key, []).append(nrm)

    out: list[float] = []
    for (u, v), nrms in edge_normals.items():
        sharp = len(nrms) != 2
        if not sharp:
            n0, n1 = nrms[0], nrms[1]
            dot = n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2]
            sharp = dot < cos_thresh
        if sharp:
            vu, vv = vertices[u], vertices[v]
            out.extend(
                [
                    round(vu[0], 4), round(vu[1], 4), round(vu[2], 4),
                    round(vv[0], 4), round(vv[1], 4), round(vv[2], 4),
                ]
            )
    return out
