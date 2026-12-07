"""Software Z-buffered 3D architectural studio renderer for Vignola's Five Orders.

Renders crisp anti-aliased orthographic and 3/4 perspective architectural studio views
(warm travertine shading, directional key/fill/rim lighting, and sharp crease-edge ink lines)
directly from the watertight :class:`ComponentMesh3D` solids into PNG images for static
documentation, EPUB, and social cards.
"""

from __future__ import annotations

import math
from fractions import Fraction
from pathlib import Path
from typing import Any

from .geometry_2d import VIGNOLA_ORDERS
from .mesh_primitives import compute_crease_edges
from .solid_3d import ComponentMesh3D, build_order_components_3d

__all__ = [
    "render_all_3d_studio_plates",
    "render_capitals_compare_png",
    "render_five_orders_lineup_png",
    "render_order_triptych_png",
]


def _require_render_deps() -> tuple[Any, Any, Any, Any]:
    """Import optional numpy + Pillow dependencies lazily so core modeling stays stdlib-only."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    return np, Image, ImageDraw, ImageFont


def _fmt_mixed(val: Fraction) -> str:
    """Format an exact Fraction as a classical mixed number (e.g. ``22 1/6``)."""
    if val.denominator == 1:
        return str(val.numerator)
    whole, rem = divmod(val.numerator, val.denominator)
    return f"{whole} {rem}/{val.denominator}" if whole else f"{rem}/{val.denominator}"


def _load_font(size: int, bold: bool = False) -> object:
    from PIL import ImageFont

    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _render_panel(
    components: list[tuple[ComponentMesh3D, float, float]],
    *,
    width: int,
    height: int,
    yaw_deg: float = -30.0,
    pitch_deg: float = 14.0,
    zoom_margin: float = 1.12,
    bg_rgb: tuple[int, int, int] = (14, 18, 26),
    z_clip: tuple[float, float] | None = None,
    return_proj_centers: bool = False,
) -> tuple[Any, list[tuple[str, float, float, float]]]:
    """Rasterize a list of ``(component, x_offset_m, z_offset_m)`` with vectorized Z-buffering."""
    np, Image, ImageDraw, _ = _require_render_deps()

    # Camera basis (yaw around Z, pitch above horizon, looking toward origin)
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    # Forward view vector from target toward camera
    cam_dir = np.array(
        [
            math.sin(yaw) * math.cos(pitch),
            -math.cos(yaw) * math.cos(pitch),
            math.sin(pitch),
        ],
        dtype=np.float64,
    )
    world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    right = np.cross(world_up, cam_dir)
    right /= np.linalg.norm(right)
    up = np.cross(cam_dir, right)
    up /= np.linalg.norm(up)

    # Collect world triangles + normals + base colors + edges
    all_v0: list[Any] = []
    all_v1: list[Any] = []
    all_v2: list[Any] = []
    all_col: list[Any] = []
    edge_segs: list[Any] = []
    comp_world_centers: list[tuple[str, Any]] = []

    for comp, x_off, z_off in components:
        verts_np = np.asarray(comp.vertices, dtype=np.float64)
        verts_np[:, 0] += x_off
        verts_np[:, 2] += z_off
        if z_clip is not None:
            c_min_z = float(verts_np[:, 2].min())
            c_max_z = float(verts_np[:, 2].max())
            if c_max_z < z_clip[0] or c_min_z > z_clip[1]:
                continue
        faces_np = np.asarray(comp.faces, dtype=np.int32)
        all_v0.append(verts_np[faces_np[:, 0]])
        all_v1.append(verts_np[faces_np[:, 1]])
        all_v2.append(verts_np[faces_np[:, 2]])
        c_arr = np.broadcast_to(
            np.asarray(comp.color_rgb, dtype=np.float64), (len(faces_np), 3)
        ).copy()
        all_col.append(c_arr)
        comp_world_centers.append((comp.name, verts_np.mean(axis=0)))

        raw_edges = compute_crease_edges(verts_np.tolist(), comp.faces, angle_deg=38.0)
        if raw_edges:
            edge_segs.append(np.asarray(raw_edges, dtype=np.float64).reshape(-1, 2, 3))

    v0 = np.concatenate(all_v0, axis=0)
    v1 = np.concatenate(all_v1, axis=0)
    v2 = np.concatenate(all_v2, axis=0)
    col = np.concatenate(all_col, axis=0)

    # Compute screen coordinates (orthographic architectural projection with subtle depth cue)
    all_pts = np.concatenate([v0, v1, v2], axis=0)
    if z_clip is not None:
        in_z = (all_pts[:, 2] >= z_clip[0]) & (all_pts[:, 2] <= z_clip[1])
        fit_pts = all_pts[in_z] if np.any(in_z) else all_pts
    else:
        fit_pts = all_pts

    fit_u = fit_pts @ right
    fit_v = fit_pts @ up
    u_min, u_max = float(fit_u.min()), float(fit_u.max())
    v_min, v_max = float(fit_v.min()), float(fit_v.max())
    u_mid = 0.5 * (u_min + u_max)
    v_mid = 0.5 * (v_min + v_max)
    span_u = max(u_max - u_min, 1e-4)
    span_v = max(v_max - v_min, 1e-4)
    scale = min(width / (span_u * zoom_margin), height / (span_v * zoom_margin))

    def proj(pts: object) -> tuple[Any, Any, Any]:
        px = (pts @ right - u_mid) * scale + 0.5 * width
        py = 0.5 * height - (pts @ up - v_mid) * scale
        pz = pts @ cam_dir  # larger pz = closer to camera
        return px, py, pz

    # Face normals & architectural three-point lighting (warm sun key, cool sky fill, rim)
    e1 = v1 - v0
    e2 = v2 - v0
    nrm = np.cross(e1, e2)
    nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.divide(nrm, np.maximum(nlen, 1e-12))

    # Back-face culling
    facing = nrm @ cam_dir
    keep = facing > 0.0
    v0, v1, v2, col, nrm = v0[keep], v1[keep], v2[keep], col[keep], nrm[keep]

    key_dir = np.array([0.48, -0.68, 0.55], dtype=np.float64)
    key_dir /= np.linalg.norm(key_dir)
    fill_dir = np.array([-0.65, -0.35, 0.30], dtype=np.float64)
    fill_dir /= np.linalg.norm(fill_dir)
    rim_dir = np.array([-0.25, 0.85, 0.45], dtype=np.float64)
    rim_dir /= np.linalg.norm(rim_dir)

    d_key = np.clip(nrm @ key_dir, 0.0, 1.0)
    d_fill = np.clip(nrm @ fill_dir, 0.0, 1.0)
    d_rim = np.clip(nrm @ rim_dir, 0.0, 1.0)
    up_hemi = 0.5 * (nrm[:, 2] + 1.0)

    # Warm sun key + cool architectural sky fill + soft ambient + rim highlight
    lit = np.zeros_like(col)
    lit[:, 0] = col[:, 0] * (0.24 + 0.72 * d_key + 0.16 * d_fill + 0.14 * d_rim + 0.08 * up_hemi)
    lit[:, 1] = col[:, 1] * (0.24 + 0.69 * d_key + 0.19 * d_fill + 0.14 * d_rim + 0.09 * up_hemi)
    lit[:, 2] = col[:, 2] * (0.26 + 0.62 * d_key + 0.24 * d_fill + 0.16 * d_rim + 0.11 * up_hemi)
    lit = np.clip(lit * 255.0, 0.0, 255.0).astype(np.uint8)

    x0, y0, z0 = proj(v0)
    x1, y1, z1 = proj(v1)
    x2, y2, z2 = proj(v2)

    img_buf = np.empty((height, width, 3), dtype=np.uint8)
    img_buf[:, :, 0] = bg_rgb[0]
    img_buf[:, :, 1] = bg_rgb[1]
    img_buf[:, :, 2] = bg_rgb[2]
    z_buf = np.full((height, width), -1e18, dtype=np.float64)

    # Vectorized per-triangle bounding-box barycentric Z-buffer rasterizer
    for i in range(len(v0)):
        ax, ay, az = x0[i], y0[i], z0[i]
        bx, by, bz = x1[i], y1[i], z1[i]
        cx, cy, cz = x2[i], y2[i], z2[i]

        min_x = max(0, int(math.floor(min(ax, bx, cx))))
        max_x = min(width - 1, int(math.ceil(max(ax, bx, cx))))
        min_y = max(0, int(math.floor(min(ay, by, cy))))
        max_y = min(height - 1, int(math.ceil(max(ay, by, cy))))
        if min_x > max_x or min_y > max_y:
            continue

        denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(denom) < 1e-6:
            continue

        xs = np.arange(min_x, max_x + 1, dtype=np.float64) + 0.5
        ys = np.arange(min_y, max_y + 1, dtype=np.float64) + 0.5
        gx, gy = np.meshgrid(xs, ys)

        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / denom
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / denom
        w2 = 1.0 - w0 - w1

        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            continue

        zp = w0 * az + w1 * bz + w2 * cz
        sub_z = z_buf[min_y : max_y + 1, min_x : max_x + 1]
        mask = inside & (zp > sub_z)
        if np.any(mask):
            sub_z[mask] = zp[mask]
            sub_img = img_buf[min_y : max_y + 1, min_x : max_x + 1]
            sub_img[mask] = lit[i]

    # Subtle architectural crease-edge ink pass tested against the Z-buffer
    if edge_segs:
        segs = np.concatenate(edge_segs, axis=0)
        p0x, p0y, p0z = proj(segs[:, 0, :])
        p1x, p1y, p1z = proj(segs[:, 1, :])
        edge_bias = 0.025
        for i in range(len(segs)):
            dx = p1x[i] - p0x[i]
            dy = p1y[i] - p0y[i]
            steps = int(max(abs(dx), abs(dy)))
            if steps <= 0 or steps > max(width, height) * 2:
                continue
            ts = np.linspace(0.0, 1.0, steps + 1)
            ex = np.rint(p0x[i] + dx * ts).astype(np.int32)
            ey = np.rint(p0y[i] + dy * ts).astype(np.int32)
            ez = p0z[i] + (p1z[i] - p0z[i]) * ts + edge_bias
            ok = (ex >= 0) & (ex < width) & (ey >= 0) & (ey < height)
            ex, ey, ez = ex[ok], ey[ok], ez[ok]
            vis = ez >= z_buf[ey, ex]
            if np.any(vis):
                vx, vy = ex[vis], ey[vis]
                # Blend subtle warm-charcoal ink lines (35% ink)
                blended = img_buf[vy, vx].astype(np.float64) * 0.62 + 12.0
                img_buf[vy, vx] = blended.astype(np.uint8)

    pil_img = Image.fromarray(img_buf, mode="RGB")

    proj_centers: list[tuple[str, float, float, float]] = []
    if return_proj_centers:
        for cname, wpt in comp_world_centers:
            px, py, _ = proj(wpt.reshape(1, 3))
            proj_centers.append((cname, float(px[0]), float(py[0]), float(wpt[2])))

    return pil_img, proj_centers


def render_five_orders_lineup_png(
    out_path: Path, module_mm: Fraction = Fraction(300, 1)
) -> Path:
    """Render all Five Vignola Orders standing side-by-side in 3D at equal module ``M``."""
    _, Image, ImageDraw, _ = _require_render_deps()
    m = float(module_mm) / 1000.0
    spacing_x = 8.4 * m
    order_list = ("tuscan", "doric", "ionic", "corinthian", "composite")
    scene_items: list[tuple[ComponentMesh3D, float, float]] = []
    for idx, slug in enumerate(order_list):
        x_off = (idx - 2.0) * spacing_x
        for comp in build_order_components_3d(slug, module_mm=module_mm):
            scene_items.append((comp, x_off, 0.0))

    w, h = 1560, 860
    panel, centers = _render_panel(
        scene_items,
        width=w,
        height=h - 125,
        yaw_deg=-16.0,
        pitch_deg=9.0,
        zoom_margin=1.10,
        return_proj_centers=True,
    )

    canvas = Image.new("RGB", (w, h), (14, 18, 26))
    canvas.paste(panel, (0, 62))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(22, bold=True)
    f_sub = _load_font(13, bold=False)
    f_lbl = _load_font(15, bold=True)
    f_meta = _load_font(12, bold=False)

    draw.text(
        (36, 16),
        "Vignola (1562) — All Five Classical Orders Modeled in Component 3D",
        fill=(242, 236, 224),
        font=f_title,
    )
    draw.text(
        (36, 44),
        "45 individually watertight 3D components (9 per order) at equal module M = 300 mm · "
        "Tuscan 22 1/6 M through Composite 32 M",
        fill=(155, 168, 188),
        font=f_sub,
    )

    # Align each caption directly beneath its column's projected pedestal_base center X
    ped_xs = [px for cname, px, _py, _wz in centers if cname == "pedestal_base"]
    for idx, slug in enumerate(order_list):
        spec = VIGNOLA_ORDERS[slug]
        cx = int(ped_xs[idx]) if idx < len(ped_xs) else int(120 + (idx + 0.5) * (w - 240) / 5.0)
        draw.text((cx, h - 46), spec.title, fill=(235, 188, 92), font=f_lbl, anchor="mm")
        draw.text(
            (cx, h - 24),
            f"{_fmt_mixed(spec.total_m)} M · {spec.parts_per_module} parts/M",
            fill=(176, 188, 206),
            font=f_meta,
            anchor="mm",
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def render_capitals_compare_png(
    out_path: Path, module_mm: Fraction = Fraction(300, 1)
) -> Path:
    """Render side-by-side 3D close-ups of all 5 sculpted Capitals + Entablatures."""
    _, Image, ImageDraw, _ = _require_render_deps()
    order_list = ("tuscan", "doric", "ionic", "corinthian", "composite")
    pw, ph = 300, 400
    w, h = pw * 5 + 40, ph + 115
    canvas = Image.new("RGB", (w, h), (14, 18, 26))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(20, bold=True)
    f_sub = _load_font(12, bold=False)
    f_lbl = _load_font(15, bold=True)
    f_meta = _load_font(11, bold=False)

    draw.text(
        (24, 14),
        "Vignola (1562) — 3D Close-Up Comparison of Capitals & Entablatures",
        fill=(242, 236, 224),
        font=f_title,
    )
    draw.text(
        (24, 40),
        "Direct 3D mesh renders: Tuscan ovolo, Doric triglyphs/mutules, Ionic Plate XX volutes, "
        "Corinthian 16 acanthus/modillions, Composite diagonal volutes",
        fill=(155, 168, 188),
        font=f_sub,
    )

    notes = {
        "tuscan": "Ovolo Echinus · Plain Frieze",
        "doric": "Annulets · Triglyphs · Mutules",
        "ionic": "Plate XX Volutes · Dentils",
        "corinthian": "16 Acanthus · Concave Abacus · Modillions",
        "composite": "Acanthus + Volutes · Double Consoles",
    }

    for idx, slug in enumerate(order_list):
        comps = build_order_components_3d(slug, module_mm=module_mm)
        spec = VIGNOLA_ORDERS[slug]
        m = float(module_mm) / 1000.0
        # Include top of shaft + capital + architrave + frieze + cornice
        upper = [(c, 0.0, 0.0) for c in comps[4:]]
        z_cap_start = float(comps[5].z_start_m) * m
        z_top = float(comps[-1].z_end_m) * m
        panel, _ = _render_panel(
            upper,
            width=pw - 8,
            height=ph,
            yaw_deg=-32.0,
            pitch_deg=15.0,
            zoom_margin=1.14,
            bg_rgb=(18, 23, 33),
            z_clip=(z_cap_start - 1.2 * m, z_top + 0.1 * m),
        )
        x0 = 20 + idx * pw
        canvas.paste(panel, (x0 + 4, 62))
        draw.rectangle([x0 + 4, 62, x0 + pw - 5, 62 + ph - 1], outline=(42, 52, 68), width=1)
        cx = x0 + pw // 2
        draw.text((cx, h - 34), spec.title, fill=(235, 188, 92), font=f_lbl, anchor="mm")
        draw.text((cx, h - 14), notes[slug], fill=(176, 188, 206), font=f_meta, anchor="mm")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def render_order_triptych_png(
    order_slug: str, out_path: Path, module_mm: Fraction = Fraction(300, 1)
) -> Path:
    """Render a 3-panel 3D study plate: Assembled, Exploded 9-Part, and Upper/Lower Details."""
    _, Image, ImageDraw, _ = _require_render_deps()
    spec = VIGNOLA_ORDERS[order_slug]
    comps = build_order_components_3d(order_slug, module_mm=module_mm)
    m = float(module_mm) / 1000.0

    w, h = 1480, 920
    canvas = Image.new("RGB", (w, h), (14, 18, 26))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(22, bold=True)
    f_sub = _load_font(13, bold=False)
    f_hdr = _load_font(14, bold=True)
    f_lbl = _load_font(11, bold=True)
    f_meta = _load_font(11, bold=False)

    draw.text(
        (28, 16),
        f"Vignola (1562) — {spec.title} ({spec.italian_title}) · 3D Component Study",
        fill=(242, 236, 224),
        font=f_title,
    )
    draw.text(
        (28, 44),
        f"Total Height = {_fmt_mixed(spec.total_m)} M (Pedestal {_fmt_mixed(spec.pedestal_m)} M · "
        f"Column {_fmt_mixed(spec.column_m)} M · Entablature {_fmt_mixed(spec.entablature_m)} M) · "
        "9 Watertight 3D Components",
        fill=(155, 168, 188),
        font=f_sub,
    )

    # Panel 1 (Left): Assembled Full Order 3/4 view
    p1_w, p1_h = 380, 810
    p1, _ = _render_panel(
        [(c, 0.0, 0.0) for c in comps],
        width=p1_w,
        height=p1_h - 32,
        yaw_deg=-28.0,
        pitch_deg=12.0,
        zoom_margin=1.10,
        bg_rgb=(18, 23, 33),
    )
    draw.rectangle([24, 82, 24 + p1_w - 1, 82 + p1_h - 1], fill=(18, 23, 33), outline=(42, 52, 68))
    canvas.paste(p1, (24, 114))
    draw.text((38, 92), "1. Assembled Order (3/4 View)", fill=(235, 188, 92), font=f_hdr)

    # Panel 2 (Center): Exploded 9-Component Vertical Breakdown with Callouts
    p2_w, p2_h = 560, 810
    explode_gap = 0.65 * m
    exploded_items = [(c, 0.0, idx * explode_gap) for idx, c in enumerate(comps)]
    p2, centers = _render_panel(
        exploded_items,
        width=p2_w - 175,
        height=p2_h - 32,
        yaw_deg=-30.0,
        pitch_deg=13.0,
        zoom_margin=1.10,
        bg_rgb=(18, 23, 33),
        return_proj_centers=True,
    )
    x_p2 = 424
    draw.rectangle(
        [x_p2, 82, x_p2 + p2_w - 1, 82 + p2_h - 1], fill=(18, 23, 33), outline=(42, 52, 68)
    )
    canvas.paste(p2, (x_p2 + 2, 114))
    draw.text((x_p2 + 14, 92), "2. Exploded 9-Component Breakdown", fill=(235, 188, 92), font=f_hdr)

    # Callout labels along the right side of Panel 2
    comp_by_name = {c.name: c for c in comps}
    sorted_centers = sorted(centers, key=lambda item: item[2])
    label_x = x_p2 + p2_w - 172
    prev_ly = 128.0
    for cname, px, py, _ in sorted_centers:
        comp = comp_by_name[cname]
        ly = max(prev_ly, 114.0 + py)
        ly = min(ly, 868.0)
        prev_ly = ly + 30.0
        sx = x_p2 + 2 + px
        sy = 114 + py
        draw.line([(sx + 28, sy), (label_x - 8, ly)], fill=(201, 146, 26), width=1)
        draw.ellipse([sx + 25, sy - 3, sx + 31, sy + 3], fill=(235, 188, 92))
        draw.text((label_x, ly - 9), comp.title, fill=(242, 236, 224), font=f_lbl)
        draw.text(
            (label_x, ly + 5),
            f"{_fmt_mixed(comp.height_m)} M · {comp.plate_ref}",
            fill=(155, 168, 188),
            font=f_meta,
        )

    # Panel 3 Top (Right Upper): Capital + Entablature Close-Up
    p3_w, p3_h = 452, 395
    x_p3 = 1004
    z_cap_start = float(comps[5].z_start_m) * m
    z_top = float(comps[-1].z_end_m) * m
    p3_top, _ = _render_panel(
        [(c, 0.0, 0.0) for c in comps[4:]],
        width=p3_w - 2,
        height=p3_h - 34,
        yaw_deg=-34.0,
        pitch_deg=16.0,
        zoom_margin=1.14,
        bg_rgb=(18, 23, 33),
        z_clip=(z_cap_start - 1.1 * m, z_top + 0.1 * m),
    )
    draw.rectangle(
        [x_p3, 82, x_p3 + p3_w - 1, 82 + p3_h - 1], fill=(18, 23, 33), outline=(42, 52, 68)
    )
    canvas.paste(p3_top, (x_p3 + 1, 114))
    draw.text((x_p3 + 14, 92), "3. Capital & Entablature Detail", fill=(235, 188, 92), font=f_hdr)

    # Panel 3 Bottom (Right Lower): Pedestal & Column Base Close-Up
    z_base_end = float(comps[3].z_end_m) * m
    p3_bot, _ = _render_panel(
        [(c, 0.0, 0.0) for c in comps[:5]],
        width=p3_w - 2,
        height=p3_h - 34,
        yaw_deg=-32.0,
        pitch_deg=15.0,
        zoom_margin=1.14,
        bg_rgb=(18, 23, 33),
        z_clip=(0.0, z_base_end + 1.6 * m),
    )
    y_p3b = 82 + p3_h + 20
    draw.rectangle(
        [x_p3, y_p3b, x_p3 + p3_w - 1, y_p3b + p3_h - 1], fill=(18, 23, 33), outline=(42, 52, 68)
    )
    canvas.paste(p3_bot, (x_p3 + 1, y_p3b + 32))
    draw.text(
        (x_p3 + 14, y_p3b + 10),
        "4. Pedestal, Column Base & Fluting Detail",
        fill=(235, 188, 92),
        font=f_hdr,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def render_all_3d_studio_plates(
    img_dir: Path, module_mm: Fraction = Fraction(300, 1)
) -> list[Path]:
    """Render all 7 studio 3D PNG plates (lineup, capitals compare, and 5 order sheets)."""
    outputs: list[Path] = []
    outputs.append(
        render_five_orders_lineup_png(img_dir / "vignola_five_orders_3d.png", module_mm=module_mm)
    )
    outputs.append(
        render_capitals_compare_png(
            img_dir / "vignola_capitals_3d_compare.png", module_mm=module_mm
        )
    )
    for slug in VIGNOLA_ORDERS:
        outputs.append(
            render_order_triptych_png(
                slug, img_dir / f"vignola_3d_{slug}.png", module_mm=module_mm
            )
        )
    return outputs
