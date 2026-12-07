"""Utilities to export build123d parts (STEP/STL/3MF), validate meshes, and
render multi-view shaded PNG previews headlessly with PyVista.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pyvista as pv
import trimesh
from build123d import Compound, Mesher, Part, export_step, export_stl
from PIL import Image, ImageDraw


def validate_part(part: Part | Compound, stl_path: Path) -> dict:
    """Inspect both the B-Rep solid and exported STL mesh for printability metrics."""
    mesh = trimesh.load_mesh(stl_path)
    bounds = mesh.bounds
    size = bounds[1] - bounds[0]
    return {
        "file": stl_path.name,
        "brep_valid": bool(part.is_valid),
        "stl_watertight": bool(mesh.is_watertight),
        "triangles": int(len(mesh.faces)),
        "size_mm": [round(float(x), 2) for x in size],
        "volume_cm3": round(float(part.volume) / 1000.0, 2),
    }


def export_part(
    part: Part | Compound,
    out_dir: Path,
    name: str,
    stl_tolerance: float = 0.05,
) -> dict:
    """Export a build123d Part/Compound to STEP, STL, and 3MF, then validate."""
    out_dir.mkdir(parents=True, exist_ok=True)
    step_path = out_dir / f"{name}.step"
    stl_path = out_dir / f"{name}.stl"
    threemf_path = out_dir / f"{name}.3mf"

    export_step(part, str(step_path))
    export_stl(part, str(stl_path), tolerance=stl_tolerance, angular_tolerance=0.1)

    exporter = Mesher()
    exporter.add_shape(part)
    exporter.write(str(threemf_path))

    stats = validate_part(part, stl_path)
    stats["step"] = str(step_path)
    stats["stl"] = str(stl_path)
    stats["3mf"] = str(threemf_path)
    return stats


def render_multiview(
    meshes: list[tuple[Path, str]] | Path,
    out_png: Path,
    title: str = "Boombox Preview",
    panel_size: tuple[int, int] = (720, 540),
) -> Path:
    """Render a 2x2 shaded multi-view PNG (Iso Front, Front, Back, Iso Back) from STL(s).

    `meshes` can be a single STL Path or a list of `(stl_path, color_hex)` tuples.
    """
    pv.OFF_SCREEN = True

    if isinstance(meshes, Path):
        mesh_specs = [(meshes, "#3B82F6")]
    else:
        mesh_specs = list(meshes)

    loaded = [(pv.read(str(p)), color) for p, color in mesh_specs]

    views = [
        ("Isometric Front", (1.2, -1.6, 0.9), (0, 0, 1)),
        ("Front", (0.0, -2.5, 0.0), (0, 0, 1)),
        ("Back", (0.0, 2.5, 0.0), (0, 0, 1)),
        ("Isometric Back", (-1.2, 1.6, 0.9), (0, 0, 1)),
    ]

    # Compute combined center and radius so all 4 views frame cleanly.
    bounds = [float("inf"), float("-inf"), float("inf"), float("-inf"), float("inf"), float("-inf")]
    for m, _ in loaded:
        b = m.bounds
        bounds[0] = min(bounds[0], b[0])
        bounds[1] = max(bounds[1], b[1])
        bounds[2] = min(bounds[2], b[2])
        bounds[3] = max(bounds[3], b[3])
        bounds[4] = min(bounds[4], b[4])
        bounds[5] = max(bounds[5], b[5])

    center = (
        (bounds[0] + bounds[1]) / 2.0,
        (bounds[2] + bounds[3]) / 2.0,
        (bounds[4] + bounds[5]) / 2.0,
    )
    diag = max(
        bounds[1] - bounds[0],
        bounds[3] - bounds[2],
        bounds[5] - bounds[4],
        1.0,
    )

    panels: list[Image.Image] = []
    for label, direction, up in views:
        plotter = pv.Plotter(off_screen=True, window_size=panel_size)
        plotter.set_background("#F8FAFC")
        for m, color in loaded:
            plotter.add_mesh(
                m,
                color=color,
                smooth_shading=True,
                split_sharp_edges=True,
                specular=0.25,
                diffuse=0.75,
                ambient=0.2,
                show_edges=False,
            )
        cam_pos = (
            center[0] + direction[0] * diag * 1.15,
            center[1] + direction[1] * diag * 1.15,
            center[2] + direction[2] * diag * 1.15,
        )
        plotter.camera_position = [cam_pos, center, up]
        plotter.add_axes(interactive=False)
        plotter.add_text(label, position="upper_left", font_size=11, color="#1E293B")
        img_arr = plotter.screenshot(return_img=True)
        plotter.close()
        panels.append(Image.fromarray(img_arr))

    w, h = panel_size
    header_h = 44
    canvas = Image.new("RGB", (w * 2, h * 2 + header_h), "#FFFFFF")
    draw = ImageDraw.Draw(canvas)
    draw.text((16, 14), title, fill="#0F172A")
    canvas.paste(panels[0], (0, header_h))
    canvas.paste(panels[1], (w, header_h))
    canvas.paste(panels[2], (0, header_h + h))
    canvas.paste(panels[3], (w, header_h + h))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return out_png
