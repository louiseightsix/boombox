"""Parametric 3D-printable CAD model for the Teenage Engineering–style Toddler Boombox.

Coordinate convention (using Plane.XZ everywhere so sketch (x, y) == world (X, Z)):
  - World X: left (-X) to right (+X), centered at 0
  - World Y: front (0) to flat back (+p.depth)
  - World Z: bottom (0) to top (+p.height, plus handle above)
  - Note: Plane.XZ has normal (0, -1, 0), so:
      * Plane.XZ.offset(-y) sits at world Y = +y
      * extrude(amount=-d) extrudes toward +Y (front -> back, INTO the case)
      * extrude(amount=+d) extrudes toward -Y (back -> front, OUTWARD from front)

Run:
    cd cad && uv run python boombox.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pyvista as pv
from build123d import (
    Axis,
    BuildPart,
    BuildSketch,
    Circle,
    Locations,
    Mode,
    Part,
    Plane,
    Polygon,
    Rectangle,
    RectangleRounded,
    SlotOverall,
    chamfer,
    extrude,
    insert,
)
from PIL import Image, ImageDraw

from params import DEFAULT_PARAMS, BoomboxParams
from render import export_part, render_multiview


def _boss_positions(p: BoomboxParams) -> list[tuple[float, float]]:
    """6 M3 screw/boss positions inset from the outer shell wall."""
    x_out = p.width / 2.0 - p.wall - p.m3_boss_d / 2.0 - 1.5
    z_bot = p.wall + p.m3_boss_d / 2.0 + 1.5
    z_top = p.height - p.wall - p.m3_boss_d / 2.0 - 1.5
    z_mid = p.speaker_bay_divider_z
    return [
        (-x_out, z_bot),
        (x_out, z_bot),
        (-x_out, z_mid),
        (x_out, z_mid),
        (-x_out, z_top),
        (x_out, z_top),
    ]


def build_front_shell(p: BoomboxParams) -> Part:
    """Build the main chunky enclosure shell (prints face-down with minimal/no supports)."""
    front = Plane.XZ                        # Y = 0, normal = -Y
    back = Plane.XZ.offset(-p.depth)        # Y = p.depth, normal = -Y (toward front)

    with BuildPart() as shell:
        # 1. Main chunky outer monolith (Y: 0 -> p.depth)
        with BuildSketch(front):
            with Locations((0, p.height / 2.0)):
                RectangleRounded(p.width, p.height, p.corner_r)
        extrude(amount=-p.depth)

        # Crisp Teenage Engineering front perimeter chamfer
        front_edges = shell.edges().filter_by_position(Axis.Y, -0.01, 0.01)
        chamfer(front_edges, length=p.front_chamfer)

        # 2. Integrated centered chunky carry handle (centered along top Y depth)
        if p.include_handle:
            handle_front_y = (p.depth - p.handle_depth) / 2.0
            handle_back_y = handle_front_y + p.handle_depth
            handle_plane = Plane.XZ.offset(-handle_front_y)
            h_total = p.handle_rise + 8.0  # Overlap 8mm cleanly into main body
            h_center_z = p.height + p.handle_rise / 2.0 - 4.0

            with BuildPart() as handle:
                with BuildSketch(handle_plane):
                    with Locations((0, h_center_z)):
                        RectangleRounded(p.handle_span, h_total, 9.0)
                    # Cut out inner grip opening cleanly inside the handle arch
                    open_w = p.handle_span - 2.0 * p.handle_leg_w
                    open_h = p.handle_rise - p.handle_bar
                    open_center_z = p.height + open_h / 2.0
                    with Locations((0, open_center_z)):
                        RectangleRounded(open_w, open_h, 5.0, mode=Mode.SUBTRACT)
                extrude(amount=-p.handle_depth)
                # Chamfer both front and back rims of the centered handle cleanly before union
                hf_edges = handle.edges().filter_by_position(
                    Axis.Y, handle_front_y - 0.01, handle_front_y + 0.01
                )
                chamfer(hf_edges, length=1.6)
                hb_edges = handle.edges().filter_by_position(
                    Axis.Y, handle_back_y - 0.01, handle_back_y + 0.01
                )
                chamfer(hb_edges, length=1.6)

            insert(handle.part)

        # Seamless chamfer all the way around the flat back perimeter
        body_back_edges = shell.edges().filter_by_position(Axis.Y, p.depth - 0.01, p.depth + 0.01)
        chamfer(body_back_edges, length=p.back_chamfer)

        # 3. Hollow interior cavity from the back (leaves front wall = p.wall and side walls = p.wall)
        inner_w = p.width - 2.0 * p.wall
        inner_h = p.height - 2.0 * p.wall
        inner_r = max(p.corner_r - p.wall, 2.0)
        with BuildSketch(back):
            with Locations((0, p.height / 2.0)):
                RectangleRounded(inner_w, inner_h, inner_r)
        extrude(amount=p.depth - p.wall, mode=Mode.SUBTRACT)

        # 4. Recessed rebate/step around the back opening so back_plate sits 100% flush
        rebate_w = p.width - 2.0 * (p.wall - 1.4)
        rebate_h = p.height - 2.0 * (p.wall - 1.4)
        rebate_r = max(p.corner_r - (p.wall - 1.4), 2.0)
        with BuildSketch(back):
            with Locations((0, p.height / 2.0)):
                RectangleRounded(rebate_w, rebate_h, rebate_r)
        extrude(amount=p.back_plate_t + 0.1, mode=Mode.SUBTRACT)

        # 5. Internal horizontal shelf dividing upper Anker speaker bay from lower electronics bay
        shelf_depth = p.depth - p.wall - p.back_plate_t - 10.0
        with BuildSketch(Plane.XZ.offset(-p.wall)):
            with Locations((0, p.speaker_bay_divider_z)):
                Rectangle(inner_w - 0.5, 2.6)
        extrude(amount=-shelf_depth)

        # Wire pass-through cutout in the rear-center of the divider shelf
        wire_plane = Plane(
            origin=(0, p.wall + shelf_depth - 6.0, p.speaker_bay_divider_z),
            x_dir=(1, 0, 0),
            z_dir=(0, 0, 1),
        )
        with BuildSketch(wire_plane):
            Rectangle(26.0, 16.0)
        extrude(amount=4.0, both=True, mode=Mode.SUBTRACT)

        # 6. Six M3 heat-set insert bosses extending from front wall to back-plate seat
        boss_len = p.depth - p.wall - p.back_plate_t - 0.15
        with BuildSketch(Plane.XZ.offset(-p.wall)):
            with Locations(_boss_positions(p)):
                Circle(p.m3_boss_d / 2.0)
        extrude(amount=-boss_len)

        # Drill M3 heat-set insert holes from the back into the bosses (10mm deep)
        with BuildSketch(Plane.XZ.offset(-(p.depth - p.back_plate_t))):
            with Locations(_boss_positions(p)):
                Circle(p.m3_insert_d / 2.0)
        extrude(amount=10.0, mode=Mode.SUBTRACT)

        # 7. Internal OLED protector-case cradle behind display window
        with BuildSketch(Plane.XZ.offset(-p.wall)):
            with Locations((0, p.mid_z)):
                RectangleRounded(p.oled_case_w + 5.0, p.oled_case_h + 5.0, 3.0)
                Rectangle(p.oled_case_w + 0.4, p.oled_case_h + 0.4, mode=Mode.SUBTRACT)
        extrude(amount=-p.oled_case_d)

        # --- FRONT FACE FEATURES (cut from Y = 0 toward +Y via negative extrude) ---

        # 8. Upper Speaker Grille Band: recessed bezel + TE dot-matrix perforations
        with BuildSketch(front):
            with Locations((0, p.grille_z_center)):
                RectangleRounded(p.grille_w, p.grille_h, 5.0)
        extrude(amount=-p.grille_recess, mode=Mode.SUBTRACT)

        nx = int((p.grille_w - 10.0) // p.grille_pitch_x)
        nz = int((p.grille_h - 8.0) // p.grille_pitch_z)
        grille_pts = [
            (
                (ix - (nx - 1) / 2.0) * p.grille_pitch_x,
                p.grille_z_center + (iz - (nz - 1) / 2.0) * p.grille_pitch_z,
            )
            for ix in range(nx)
            for iz in range(nz)
        ]
        with BuildSketch(front):
            with Locations(grille_pts):
                Circle(p.grille_hole_d / 2.0)
        extrude(amount=-(p.wall + 2.0), mode=Mode.SUBTRACT)

        # 9. Middle Band — Center: Recessed OLED bezel + viewing window
        with BuildSketch(front):
            with Locations((0, p.mid_z)):
                RectangleRounded(p.oled_bezel_w, p.oled_bezel_h, 3.5)
        extrude(amount=-p.oled_bezel_recess, mode=Mode.SUBTRACT)

        with BuildSketch(front):
            with Locations((0, p.mid_z)):
                RectangleRounded(p.oled_window_w, p.oled_window_h, 1.5)
        extrude(amount=-(p.wall + 2.0), mode=Mode.SUBTRACT)

        # 10. Middle Band — Left (Power) & Right (Volume) recessed switch wells + holes
        with BuildSketch(front):
            with Locations((-p.switch_x_offset, p.mid_z), (p.switch_x_offset, p.mid_z)):
                Circle(p.switch_well_d / 2.0)
        extrude(amount=-p.switch_well_depth, mode=Mode.SUBTRACT)

        with BuildSketch(front):
            with Locations((-p.switch_x_offset, p.mid_z)):
                Circle(p.power_hole_d / 2.0)
            with Locations((p.switch_x_offset, p.mid_z)):
                Circle(p.vol_hole_d / 2.0)
        extrude(amount=-(p.wall + 2.0), mode=Mode.SUBTRACT)

        # Debossed Teenage Engineering geometric icons for Power (I / O) and Volume (+ / -)
        icon_depth = 1.0
        with BuildSketch(front):
            # Power (left): I above, O ring below
            with Locations((-p.switch_x_offset, p.mid_z + 15.2)):
                Rectangle(1.8, 5.0)
            with Locations((-p.switch_x_offset, p.mid_z - 15.2)):
                Circle(2.7)
                Circle(1.2, mode=Mode.SUBTRACT)
            # Volume (right): '+' above, '-' below
            with Locations((p.switch_x_offset, p.mid_z + 15.2)):
                Rectangle(5.4, 1.8)
                Rectangle(1.8, 5.4)
            with Locations((p.switch_x_offset, p.mid_z - 15.2)):
                Rectangle(5.4, 1.8)
        extrude(amount=-icon_depth, mode=Mode.SUBTRACT)

        # 11. Bottom Band — Unified TE pill bay + 3 chunky transport buttons (Stop, Prev, Play/Next)
        with BuildSketch(front):
            with Locations((0, p.btn_z)):
                RectangleRounded(p.btn_bay_w, p.btn_bay_h, p.btn_bay_h / 2.0 - 0.5)
        extrude(amount=-p.btn_bay_recess, mode=Mode.SUBTRACT)

        btn_xs = [-p.btn_spacing, 0.0, p.btn_spacing]
        with BuildSketch(front):
            with Locations([(bx, p.btn_z) for bx in btn_xs]):
                Circle(p.btn_hole_d / 2.0)
        extrude(amount=-(p.wall + 2.0), mode=Mode.SUBTRACT)

        # Debossed crisp geometric icons centered above each button (Stop ■, Prev |◄, Play/Next ►|)
        icon_z = p.btn_z + p.btn_bay_h / 2.0 + 4.4
        with BuildSketch(front):
            # Left: Stop (solid square)
            with Locations((-p.btn_spacing, icon_z)):
                Rectangle(5.0, 5.0)
            # Center: Prev (vertical bar + left-pointing triangle)
            with Locations((-3.1, icon_z)):
                Rectangle(1.6, 5.2)
            with Locations((1.2, icon_z)):
                Polygon([(-2.8, 0.0), (2.6, 2.8), (2.6, -2.8)])
            # Right: Play/Next (right-pointing triangle + vertical bar)
            with Locations((p.btn_spacing - 1.2, icon_z)):
                Polygon([(2.8, 0.0), (-2.6, 2.8), (-2.6, -2.8)])
            with Locations((p.btn_spacing + 3.1, icon_z)):
                Rectangle(1.6, 5.2)
        extrude(amount=-icon_depth, mode=Mode.SUBTRACT)

        # 12. Right-side recessed USB-C charging port (usable while lying flat on floor!)
        right_wall_plane = Plane(
            origin=(p.width / 2.0, p.depth - p.usbc_y_from_back, p.usbc_z),
            x_dir=(0, 1, 0),
            z_dir=(1, 0, 0),
        )
        with BuildSketch(right_wall_plane):
            SlotOverall(p.usbc_w, p.usbc_h)
        extrude(amount=-(p.wall + 3.0), mode=Mode.SUBTRACT)

    return shell.part


def build_back_plate(p: BoomboxParams) -> Part:
    """Build the 100% flat flush-fitting back cover with 6 countersunk M3 holes."""
    plate_w = p.width - 2.0 * (p.wall - 1.4) - 2.0 * p.fit_clearance
    plate_h = p.height - 2.0 * (p.wall - 1.4) - 2.0 * p.fit_clearance
    plate_r = max(p.corner_r - (p.wall - 1.4) - p.fit_clearance, 2.0)

    back = Plane.XZ.offset(-p.depth)  # Y = p.depth, normal points inward (-Y)
    with BuildPart() as plate:
        with BuildSketch(back):
            with Locations((0, p.height / 2.0)):
                RectangleRounded(plate_w, plate_h, plate_r)
        extrude(amount=p.back_plate_t)

        # 6 through clearance holes
        with BuildSketch(back):
            with Locations(_boss_positions(p)):
                Circle(p.m3_clearance_d / 2.0)
        extrude(amount=p.back_plate_t + 1.0, mode=Mode.SUBTRACT)

        # 90-degree countersinks on outer back face so M3 flat-head screws sit below flush
        with BuildSketch(back):
            with Locations(_boss_positions(p)):
                Circle(p.m3_csk_d / 2.0)
        extrude(amount=1.8, taper=45.0, mode=Mode.SUBTRACT)

    return plate.part


def build_button_cap(p: BoomboxParams, x: float = 0.0, z: float | None = None) -> Part:
    """Build a chunky Teenage Engineering–style push button cap protruding from button bay."""
    cz = p.btn_z if z is None else z
    cap_h = 6.5
    base_plane = Plane.XZ.offset(-p.btn_bay_recess)  # Starts inside button bay at Y = btn_bay_recess
    top_y = p.btn_bay_recess - cap_h

    with BuildPart() as cap:
        with BuildSketch(base_plane):
            with Locations((x, cz)):
                Circle(p.btn_cap_d / 2.0)
        extrude(amount=cap_h)  # +amount goes toward -Y (outward from front!)

        top_edge = cap.edges().filter_by_position(Axis.Y, top_y - 0.1, top_y + 0.1)
        chamfer(top_edge, length=1.6)

        # Subtle finger recess on the cap face
        with BuildSketch(Plane.XZ.offset(-top_y)):
            with Locations((x, cz)):
                Circle(p.btn_cap_d / 2.0 - 4.0)
        extrude(amount=-0.8, mode=Mode.SUBTRACT)

    return cap.part


def build_preview_hardware(p: BoomboxParams) -> dict[str, Part]:
    """Non-printed visual mockup parts (OLED glass + 2 toggle switches) for realistic renders."""
    parts: dict[str, Part] = {}

    # Dark OLED glass sitting cleanly inside recessed bezel (0.3mm proud of bezel floor to avoid Z-fighting)
    with BuildPart() as oled:
        with BuildSketch(Plane.XZ.offset(-(p.oled_bezel_recess - 0.35))):
            with Locations((0, p.mid_z)):
                RectangleRounded(p.oled_bezel_w - 0.8, p.oled_bezel_h - 0.8, 2.8)
        extrude(amount=-1.8)
    parts["mock_oled"] = oled.part

    # Toggle switch nuts & bats (Left = Power, Right = Volume)
    with BuildPart() as toggles:
        for sx, nut_r, bat_r, bat_h in [
            (-p.switch_x_offset, 7.2, 3.0, 12.0),
            (p.switch_x_offset, 5.4, 2.1, 10.5),
        ]:
            with BuildSketch(Plane.XZ.offset(-p.switch_well_depth)):
                with Locations((sx, p.mid_z)):
                    Circle(nut_r)
            extrude(amount=3.0)
            with BuildSketch(Plane.XZ.offset(-(p.switch_well_depth - 3.0))):
                with Locations((sx, p.mid_z)):
                    Circle(bat_r)
            extrude(amount=bat_h)
    parts["mock_toggles"] = toggles.part

    return parts


def render_interior_view(
    front_stl: Path,
    back_stl: Path,
    out_png: Path,
    panel_size: tuple[int, int] = (720, 540),
) -> Path:
    """Render a 2-panel interior inspection view (rear open shell + exploded back plate)."""
    pv.OFF_SCREEN = True
    front_m = pv.read(str(front_stl))
    back_m = pv.read(str(back_stl))
    back_exploded = back_m.copy()
    back_exploded.translate((0, 48, 0), inplace=True)

    bounds = front_m.bounds
    center = (
        (bounds[0] + bounds[1]) / 2.0,
        (bounds[2] + bounds[3]) / 2.0,
        (bounds[4] + bounds[5]) / 2.0,
    )
    diag = max(bounds[1] - bounds[0], bounds[3] - bounds[2], bounds[5] - bounds[4])

    specs = [
        (
            "Interior Cavity (Speaker Bay + OLED Cradle + M3 Bosses)",
            [(front_m, "#E6E3DC")],
            (-0.75, 1.85, 0.65),
        ),
        (
            "Exploded Flat Back Plate (6x Countersunk M3)",
            [(front_m, "#E6E3DC"), (back_exploded, "#CFCBC2")],
            (-1.1, 1.6, 0.75),
        ),
    ]

    panels = []
    for label, meshes, direction in specs:
        plotter = pv.Plotter(off_screen=True, window_size=panel_size)
        plotter.set_background("#F8FAFC")
        for m, color in meshes:
            plotter.add_mesh(
                m,
                color=color,
                smooth_shading=True,
                split_sharp_edges=True,
                specular=0.2,
                diffuse=0.78,
                ambient=0.22,
            )
        cam_pos = (
            center[0] + direction[0] * diag * 1.25,
            center[1] + direction[1] * diag * 1.25,
            center[2] + direction[2] * diag * 1.25,
        )
        plotter.camera_position = [cam_pos, center, (0, 0, 1)]
        plotter.add_axes(interactive=False)
        plotter.add_text(label, position="upper_left", font_size=10, color="#1E293B")
        panels.append(Image.fromarray(plotter.screenshot(return_img=True)))
        plotter.close()

    w, h = panel_size
    header_h = 44
    canvas = Image.new("RGB", (w * 2, h + header_h), "#FFFFFF")
    draw = ImageDraw.Draw(canvas)
    draw.text((16, 14), "Boombox v0 - Interior & Assembly Check", fill="#0F172A")
    canvas.paste(panels[0], (0, header_h))
    canvas.paste(panels[1], (w, header_h))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return out_png


def main() -> None:
    p = DEFAULT_PARAMS
    out_dir = Path(__file__).parent / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Building parametric parts...")
    front_shell = build_front_shell(p)
    back_plate = build_back_plate(p)
    btn_stop = build_button_cap(p, x=-p.btn_spacing)
    btn_prev = build_button_cap(p, x=0.0)
    btn_play = build_button_cap(p, x=p.btn_spacing)

    # Export printable parts (STEP + STL + 3MF)
    results = [
        export_part(front_shell, out_dir, "front_shell"),
        export_part(back_plate, out_dir, "back_plate"),
        export_part(btn_prev, out_dir, "button_cap"),
    ]
    print(json.dumps(results, indent=2))

    # Export positioned preview meshes for the TE colorway render
    preview_dir = out_dir / "_preview"
    stop_stl = Path(export_part(btn_stop, preview_dir, "btn_stop")["stl"])
    prev_stl = Path(export_part(btn_prev, preview_dir, "btn_prev")["stl"])
    play_stl = Path(export_part(btn_play, preview_dir, "btn_play")["stl"])
    mocks = build_preview_hardware(p)
    oled_stl = Path(export_part(mocks["mock_oled"], preview_dir, "mock_oled")["stl"])
    toggles_stl = Path(export_part(mocks["mock_toggles"], preview_dir, "mock_toggles")["stl"])

    # Render assembled 4-view in Teenage Engineering colorway
    assembled_png = render_multiview(
        meshes=[
            (out_dir / "front_shell.stl", "#E6E3DC"),  # Matte warm light gray (TE Field shell)
            (out_dir / "back_plate.stl", "#D5D1C8"),   # Slightly darker warm gray flat back
            (oled_stl, "#1C1E21"),                     # Charcoal OLED display window
            (toggles_stl, "#9EA3A8"),                  # Brushed aluminum toggle switches
            (stop_stl, "#363A40"),                     # Dark charcoal Stop button
            (prev_stl, "#F2B705"),                     # TE warm ochre/yellow Prev button
            (play_stl, "#FF571A"),                     # Iconic TE bright orange Play/Next button
        ],
        out_png=out_dir / "boombox_assembled.png",
        title="Boombox v0 - Teenage Engineering Concept (186 x 62 x 162 mm w/ handle)",
    )
    print(f"Rendered assembled preview: {assembled_png}")

    # Render interior inspection view
    interior_png = render_interior_view(
        front_stl=out_dir / "front_shell.stl",
        back_stl=out_dir / "back_plate.stl",
        out_png=out_dir / "boombox_interior.png",
    )
    print(f"Rendered interior preview: {interior_png}")


if __name__ == "__main__":
    main()
