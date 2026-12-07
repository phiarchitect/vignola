"""Exact-rational 2D geometric models and .euclid-graphic SVG plates for Vignola (1562)."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from xml.sax.saxutils import escape

__all__ = [
    "IONIC_VOLUTE_CENTERS",
    "VIGNOLA_ORDERS",
    "VignolaOrderSpec",
    "entasis_profile",
    "ionic_volute_arcs",
    "render_ionic_volute_svg",
    "render_vignola_entasis_svg",
]


@dataclass(frozen=True, slots=True)
class VignolaOrderSpec:
    """Exact modular heights (in module M = lower shaft radius) from Vignola (1562)."""

    slug: str
    title: str
    italian_title: str
    parts_per_module: int
    pedestal_m: Fraction
    base_m: Fraction
    shaft_m: Fraction
    capital_m: Fraction
    architrave_m: Fraction
    frieze_m: Fraction
    cornice_m: Fraction
    upper_radius_m: Fraction = Fraction(5, 6)

    @property
    def column_m(self) -> Fraction:
        """Total column height in modules M."""
        return self.base_m + self.shaft_m + self.capital_m

    @property
    def entablature_m(self) -> Fraction:
        """Total entablature height in modules M."""
        return self.architrave_m + self.frieze_m + self.cornice_m

    @property
    def total_m(self) -> Fraction:
        """Total height (pedestal + column + entablature) in modules M."""
        return self.pedestal_m + self.column_m + self.entablature_m


VIGNOLA_ORDERS: dict[str, VignolaOrderSpec] = {
    "tuscan": VignolaOrderSpec(
        "tuscan", "Tuscan Order", "Ordine Toscano", 12,
        Fraction(14, 3), Fraction(1), Fraction(12), Fraction(1),
        Fraction(1), Fraction(7, 6), Fraction(4, 3),
    ),
    "doric": VignolaOrderSpec(
        "doric", "Doric Order", "Ordine Dorico", 12,
        Fraction(16, 3), Fraction(1), Fraction(14), Fraction(1),
        Fraction(1), Fraction(3, 2), Fraction(3, 2),
    ),
    "ionic": VignolaOrderSpec(
        "ionic", "Ionic Order", "Ordine Ionico", 18,
        Fraction(6), Fraction(1), Fraction(49, 3), Fraction(2, 3),
        Fraction(5, 4), Fraction(3, 2), Fraction(7, 4),
    ),
    "corinthian": VignolaOrderSpec(
        "corinthian", "Corinthian Order", "Ordine Corintio", 18,
        Fraction(7), Fraction(1), Fraction(50, 3), Fraction(7, 3),
        Fraction(3, 2), Fraction(3, 2), Fraction(2),
    ),
    "composite": VignolaOrderSpec(
        "composite", "Composite Order", "Ordine Composito", 18,
        Fraction(7), Fraction(1), Fraction(50, 3), Fraction(7, 3),
        Fraction(3, 2), Fraction(3, 2), Fraction(2),
    ),
}


# Vignola Plate XX: Twelve quarter-circle compass centers inside the Ionic volute eye
# (exact eye-radius units around center (0, 0), stepping inward in 3 full revolutions).
IONIC_VOLUTE_CENTERS: tuple[tuple[int, Fraction, Fraction, Fraction], ...] = (
    (1, Fraction(0), Fraction(1, 2), Fraction(9, 1)),
    (2, Fraction(1, 2), Fraction(1, 2), Fraction(17, 2)),
    (3, Fraction(1, 2), Fraction(0), Fraction(8, 1)),
    (4, Fraction(0), Fraction(0), Fraction(15, 2)),
    (5, Fraction(0), Fraction(1, 3), Fraction(20, 3)),
    (6, Fraction(1, 3), Fraction(1, 3), Fraction(19, 3)),
    (7, Fraction(1, 3), Fraction(0), Fraction(6, 1)),
    (8, Fraction(0), Fraction(0), Fraction(17, 3)),
    (9, Fraction(0), Fraction(1, 6), Fraction(29, 6)),
    (10, Fraction(1, 6), Fraction(1, 6), Fraction(28, 6)),
    (11, Fraction(1, 6), Fraction(0), Fraction(27, 6)),
    (12, Fraction(0), Fraction(0), Fraction(26, 6)),
)


def entasis_profile(
    order_slug: str,
    samples: int = 12,
) -> list[tuple[Fraction, Fraction]]:
    """Compute exact rational ``(radius_M, height_M)`` shaft stations for Vignola's entasis law.

    Lower third rises strictly cylindrically at radius ``1M``; upper two-thirds diminish
    smoothly along Vignola's rational parabolic curve to ``5/6 M`` at the astragal necking.

    Args:
        order_slug: Order key (``"tuscan"`` through ``"composite"``).
        samples: Number of uniform vertical intervals (must be >= 3).

    Returns:
        List of exact ``(radius_M, z_M)`` pairs from base ``z = 0`` to necking ``z = shaft_m``.

    Raises:
        ValueError: If ``order_slug`` is unknown or ``samples < 3``.
    """
    if order_slug not in VIGNOLA_ORDERS:
        raise ValueError(f"Unknown Vignola order: {order_slug!r}")
    if samples < 3:
        raise ValueError(f"samples must be >= 3, got {samples}")
    spec = VIGNOLA_ORDERS[order_slug]
    lower_third = Fraction(1, 3)
    pts: list[tuple[Fraction, Fraction]] = []
    for i in range(samples + 1):
        t = Fraction(i, samples)
        z_m = t * spec.shaft_m
        if t <= lower_third:
            r_m = Fraction(1, 1)
        else:
            u = (t - lower_third) / Fraction(2, 3)
            r_m = Fraction(1, 1) - (Fraction(1, 1) - spec.upper_radius_m) * (u * u)
        pts.append((r_m, z_m))
    return pts


def ionic_volute_arcs() -> list[dict[str, Fraction]]:
    """Return the twelve compass-constructed quarter-circle arc descriptors of Vignola Plate XX.

    Returns:
        List of dictionaries with exact ``index``, ``cx``, ``cy``, and ``radius`` in eye units.
    """
    return [
        {"index": Fraction(idx), "cx": cx, "cy": cy, "radius": rad}
        for idx, cx, cy, rad in IONIC_VOLUTE_CENTERS
    ]


def _seg_path(x1: float, y1: float, x2: float, y2: float) -> str:
    """Build a 3-vertex midpoint SVG path for GEOMETOR tick compatibility."""
    mx = (x1 + x2) / 2.0
    my = (y1 + y2) / 2.0
    return f"M {x1:.2f} {y1:.2f} L {mx:.2f} {my:.2f} L {x2:.2f} {y2:.2f}"


def _euclid_defs() -> list[str]:
    """Return standard GEOMETOR SVG ``<defs>`` midpoint equality tick markers."""
    return [
        "  <defs>",
        '    <marker id="geom-tick-1" viewBox="-6 -6 12 12" markerWidth="12" '
        'markerHeight="12" orient="auto" markerUnits="userSpaceOnUse">',
        '      <path d="M 0 -5 L 0 5" stroke="var(--geom-assert, #2e8b57)" stroke-width="1.6"/>',
        "    </marker>",
        '    <marker id="geom-tick-2" viewBox="-6 -6 12 12" markerWidth="12" '
        'markerHeight="12" orient="auto" markerUnits="userSpaceOnUse">',
        '      <path d="M -2 -5 L -2 5 M 2 -5 L 2 5" '
        'stroke="var(--geom-assert, #2e8b57)" stroke-width="1.4"/>',
        "    </marker>",
        '    <marker id="geom-tick-3" viewBox="-6 -6 12 12" markerWidth="12" '
        'markerHeight="12" orient="auto" markerUnits="userSpaceOnUse">',
        '      <path d="M -3 -5 L -3 5 M 0 -5 L 0 5 M 3 -5 L 3 5" '
        'stroke="var(--geom-assert, #2e8b57)" stroke-width="1.3"/>',
        "    </marker>",
        "  </defs>",
    ]


def render_vignola_entasis_svg(order_slug: str = "corinthian") -> str:
    """Render Vignola Plate XXXI entasis construction as a 5-layer ``.euclid-graphic`` SVG.

    Args:
        order_slug: Classical order key (default ``"corinthian"``).

    Returns:
        XML-valid interactive ``.euclid-graphic`` SVG string with zero inline ``<script>``.
    """
    spec = VIGNOLA_ORDERS[order_slug]
    stations = entasis_profile(order_slug, samples=12)
    w, h = 560, 560
    cx = 280.0
    y_bot = 500.0
    y_top = 80.0
    scale_y = (y_bot - y_top) / float(spec.shaft_m)
    scale_x = 96.0  # Exaggerated radial scale so 1M -> 5/6M diminution reads crisply

    y_third = y_bot - (float(spec.shaft_m) / 3.0) * scale_y
    r_bot = 1.0 * scale_x
    r_top = float(spec.upper_radius_m) * scale_x

    left_pts = [(cx - float(r) * scale_x, y_bot - float(z) * scale_y) for r, z in stations]
    right_pts = [
        (cx + float(r) * scale_x, y_bot - float(z) * scale_y) for r, z in reversed(stations)
    ]
    poly_str = " ".join(f"{x:.2f},{y:.2f}" for x, y in (left_pts + right_pts))

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="geometor-svg euclid-graphic" '
        f'data-coord-space="math" data-graphic-id="vignola-entasis-{escape(order_slug)}" '
        f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="Vignola Plate XXXI Entasis Construction ({escape(spec.title)})">',
        "  <style>",
        "    .svg-bg { fill: var(--geom-bg, #12151c); }",
        "    .shaft-fill { fill: var(--geom-accent, #c9921a); fill-opacity: 0.14; "
        "stroke: var(--geom-fg, #f0eadc); stroke-width: 1.8; }",
        "    .guide { stroke: var(--geom-accent, #c9921a); stroke-width: 1.1; "
        "stroke-dasharray: 5 4; fill: none; }",
        "    .axis { stroke: var(--geom-fg, #f0eadc); stroke-width: 1.2; fill: none; }",
        "    .pt { fill: var(--geom-accent, #c9921a); stroke: var(--geom-fg, #f0eadc); "
        "stroke-width: 1.2; }",
        "    .lbl { font-family: Georgia, serif; fill: var(--geom-fg, #f0eadc); font-size: 12px; }",
        "    .sub { font-family: monospace; fill: var(--geom-fg, #a7b3c6); font-size: 10.5px; }",
        "    @media (prefers-color-scheme: light) {",
        "      .svg-bg { fill: var(--geom-bg, #f8f6f1); }",
        "      .shaft-fill, .axis { stroke: var(--geom-fg, #1d2430); }",
        "      .lbl, .sub { fill: var(--geom-fg, #1d2430); }",
        "    }",
        "  </style>",
        *_euclid_defs(),
        f'  <rect class="svg-bg" x="0" y="0" width="{w}" height="{h}"/>',
        '  <g data-layer="graphics" id="graphics">',
        f'    <polygon class="shaft-fill" data-ref="&lt; A B C D &gt;" points="{poly_str}"/>',
        "  </g>",
        '  <g data-layer="highlights" id="highlights" style="pointer-events: none;">',
        f'    <path class="guide geom-overlay" data-ref="/ A C /" '
        f'd="{_seg_path(cx - r_bot, y_third, cx + r_bot, y_third)}"/>',
        "  </g>",
        '  <g data-layer="elements" id="elements">',
        f'    <path class="axis" data-ref="[ O Z ]" '
        f'd="{_seg_path(cx, y_bot + 16, cx, y_top - 16)}"/>',
        f'    <path class="axis" data-ref="/ A B /" '
        f'd="{_seg_path(cx - r_bot, y_bot, cx + r_bot, y_bot)}"/>',
        f'    <path class="axis" data-ref="/ E F /" '
        f'd="{_seg_path(cx - r_top, y_top, cx + r_top, y_top)}"/>',
        f'    <circle class="guide" data-ref="( M C )" cx="{cx:.2f}" cy="{y_third:.2f}" '
        f'r="{r_bot:.2f}"/>',
        "  </g>",
        '  <g data-layer="points" id="points">',
        f'    <circle class="pt" data-ref="O" cx="{cx:.2f}" cy="{y_bot:.2f}" r="3.5"/>',
        f'    <circle class="pt" data-ref="M" cx="{cx:.2f}" cy="{y_third:.2f}" r="3.5"/>',
        f'    <circle class="pt" data-ref="Z" cx="{cx:.2f}" cy="{y_top:.2f}" r="3.5"/>',
        f'    <circle class="pt" data-ref="A" cx="{cx - r_bot:.2f}" cy="{y_bot:.2f}" r="3.5"/>',
        f'    <circle class="pt" data-ref="C" cx="{cx - r_bot:.2f}" cy="{y_third:.2f}" r="3.5"/>',
        f'    <circle class="pt" data-ref="E" cx="{cx - r_top:.2f}" cy="{y_top:.2f}" r="3.5"/>',
        "  </g>",
        '  <g data-layer="labels" id="labels">',
        f'    <text class="lbl" x="280" y="30" text-anchor="middle">'
        f"Vignola (1562) Plate XXXI — Entasis Construction ({escape(spec.title)})</text>",
        f'    <text class="sub" x="280" y="48" text-anchor="middle">'
        f"Shaft = {spec.shaft_m}M · Lower 1/3 Cylinder (R = 1M) · "
        f"Upper 2/3 Diminution (R = 5/6M)</text>",
        f'    <text class="lbl" x="{cx - r_bot - 14:.1f}" y="{y_bot + 4:.1f}" '
        'text-anchor="end">A (1M)</text>',
        f'    <text class="lbl" x="{cx - r_bot - 14:.1f}" y="{y_third + 4:.1f}" '
        'text-anchor="end">C (1/3 H)</text>',
        f'    <text class="lbl" x="{cx - r_top - 14:.1f}" y="{y_top + 4:.1f}" '
        'text-anchor="end">E (5/6M)</text>',
        f'    <text class="lbl" x="{cx + 8:.1f}" y="{y_bot + 16:.1f}">O</text>',
        f'    <text class="lbl" x="{cx + 8:.1f}" y="{y_third - 6:.1f}">M</text>',
        f'    <text class="lbl" x="{cx + 8:.1f}" y="{y_top - 6:.1f}">Z</text>',
        "  </g>",
        "</svg>",
    ]
    return "\n".join(lines) + "\n"


def render_ionic_volute_svg() -> str:
    """Render Vignola Plate XX Ionic volute 12-center spiral as an ``.euclid-graphic`` SVG.

    Returns:
        XML-valid interactive ``.euclid-graphic`` SVG string.
    """
    w, h = 520, 520
    ox, oy = 260.0, 278.0
    scale = 20.0

    # Walk the 12 quarter-circle compass arcs clockwise around the Ionic eye
    angles_quad = [
        (0, -1, 1, 0),   # Top -> Right
        (1, 0, 0, 1),    # Right -> Bottom
        (0, 1, -1, 0),   # Bottom -> Left
        (-1, 0, 0, -1),  # Left -> Top
    ]
    arc_paths: list[str] = []
    for idx, cx_f, cy_f, rad_f in IONIC_VOLUTE_CENTERS:
        cx_px = ox + float(cx_f) * scale
        cy_px = oy - float(cy_f) * scale
        r_px = float(rad_f) * scale
        sx_dir, sy_dir, ex_dir, ey_dir = angles_quad[(idx - 1) % 4]
        x1 = cx_px + sx_dir * r_px
        y1 = cy_px + sy_dir * r_px
        x2 = cx_px + ex_dir * r_px
        y2 = cy_px + ey_dir * r_px
        arc_paths.append(
            f'    <path class="spiral" data-ref="( C{idx} P{idx} )" '
            f'd="M {x1:.2f} {y1:.2f} A {r_px:.2f} {r_px:.2f} 0 0 1 {x2:.2f} {y2:.2f}"/>'
        )

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="geometor-svg euclid-graphic" '
        f'data-coord-space="math" data-graphic-id="vignola-ionic-volute" '
        f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        'aria-label="Vignola Plate XX Twelve-Center Ionic Volute Spiral Construction">',
        "  <style>",
        "    .svg-bg { fill: var(--geom-bg, #12151c); }",
        "    .spiral { stroke: var(--geom-accent, #e0a82e); stroke-width: 2.2; fill: none; }",
        "    .guide { stroke: var(--geom-fg, #9fb0c8); stroke-width: 1; "
        "stroke-dasharray: 4 3; fill: none; }",
        "    .eye { fill: var(--geom-accent, #e0a82e); fill-opacity: 0.25; "
        "stroke: var(--geom-fg, #f0eadc); stroke-width: 1.4; }",
        "    .pt { fill: var(--geom-fg, #f0eadc); }",
        "    .lbl { font-family: Georgia, serif; fill: var(--geom-fg, #f0eadc); font-size: 13px; }",
        "    .sub { font-family: monospace; fill: var(--geom-fg, #a7b3c6); font-size: 10.5px; }",
        "    @media (prefers-color-scheme: light) {",
        "      .svg-bg { fill: var(--geom-bg, #f8f6f1); }",
        "      .spiral { stroke: var(--geom-accent, #b8860b); }",
        "      .guide, .eye { stroke: var(--geom-fg, #1d2430); }",
        "      .pt, .lbl, .sub { fill: var(--geom-fg, #1d2430); }",
        "    }",
        "  </style>",
        *_euclid_defs(),
        f'  <rect class="svg-bg" x="0" y="0" width="{w}" height="{h}"/>',
        '  <g data-layer="graphics" id="graphics">',
        f'    <circle class="eye" data-ref="( O E )" cx="{ox:.2f}" cy="{oy:.2f}" r="{scale:.2f}"/>',
        "  </g>",
        '  <g data-layer="highlights" id="highlights" style="pointer-events: none;"/>',
        '  <g data-layer="elements" id="elements">',
        f'    <path class="guide" data-ref="[ H1 H2 ]" d="{_seg_path(40, oy, 480, oy)}"/>',
        f'    <path class="guide" data-ref="[ V1 V2 ]" d="{_seg_path(ox, 70, ox, 480)}"/>',
        *arc_paths,
        "  </g>",
        '  <g data-layer="points" id="points">',
        f'    <circle class="pt" data-ref="O" cx="{ox:.2f}" cy="{oy:.2f}" r="3"/>',
        "  </g>",
        '  <g data-layer="labels" id="labels">',
        '    <text class="lbl" x="260" y="32" text-anchor="middle">'
        "Vignola (1562) Plate XX — Ionic Volute 12-Center Spiral</text>",
        '    <text class="sub" x="260" y="50" text-anchor="middle">'
        "Three Revolutions · 12 Quarter-Circle Compass Centers Inside the Eye (Occhio)</text>",
        "  </g>",
        "</svg>",
    ]
    return "\n".join(lines) + "\n"
