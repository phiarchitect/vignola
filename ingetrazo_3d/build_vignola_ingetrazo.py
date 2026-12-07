"""Build native IngeTrazo 0.6.0 ``.igz`` 3D projects for all Five Vignola Orders (45 components).

Run with IngeTrazo's Python environment::

    /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python ingetrazo_3d/build_vignola_ingetrazo.py
"""

from __future__ import annotations

import os
import sys
from fractions import Fraction
from pathlib import Path

INGETRAZO_ROOT = Path("/home/phi/PROJECTS/phi-WORKS/ingetrazo")
REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (INGETRAZO_ROOT, REPO_ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from phiarchitect.vignola.models import (  # noqa: E402
    VIGNOLA_ORDERS,
    build_order_components_3d,
)


def _add_component_to_scene(
    scene: object,
    comp: object,
    *,
    x_offset: float,
    layer_name: str,
) -> None:
    from core.group import Group
    from core.mesh import Mesh
    from PySide6.QtGui import QVector3D

    m = Mesh()
    for a, b, c in comp.faces:
        va = comp.vertices[a]
        vb = comp.vertices[b]
        vc = comp.vertices[c]
        pts = [
            QVector3D(va[0] + x_offset, va[1], va[2]),
            QVector3D(vb[0] + x_offset, vb[1], vb[2]),
            QVector3D(vc[0] + x_offset, vc[1], vc[2]),
        ]
        f = m.add_face(pts)
        if f is not None:
            r, g, b_col = comp.color_rgb
            f.attrs["color"] = (r, g, b_col, 1.0)
    grp = Group(m, name=f"{comp.order_slug.title()} · {comp.title}")
    grp.layer = layer_name
    grp.material = {"color": comp.color_rgb, "opacity": 1.0}
    scene.groups.append(grp)


def main() -> None:
    """Generate native ``vignola_five_orders.igz`` containing all 45 classical components."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from core.layers import Layer
    from core.scene import Scene
    from formats.igz import save_scene
    from PySide6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication(sys.argv)
    out_dir = REPO_ROOT / "ingetrazo_3d"
    out_dir.mkdir(parents=True, exist_ok=True)

    module_mm = Fraction(300, 1)
    m_unit = float(module_mm) / 1000.0
    spacing_x = 6.2 * m_unit

    scene = Scene()
    scene.clear()
    for idx, slug in enumerate(VIGNOLA_ORDERS):
        layer_name = f"{idx + 1}_{slug.title()}"
        scene.layers.append(Layer(layer_name))
        x_off = (idx - 2.0) * spacing_x
        for comp in build_order_components_3d(slug, module_mm=module_mm):
            _add_component_to_scene(scene, comp, x_offset=x_off, layer_name=layer_name)

    scene.version += 1
    igz_path = out_dir / "vignola_five_orders.igz"
    save_scene(scene, igz_path)
    total_faces = sum(len(g.mesh.faces) for g in scene.groups)
    print(
        f"Saved IngeTrazo project: {igz_path} ({len(scene.groups)} components, {total_faces} faces)"
    )


if __name__ == "__main__":
    main()
