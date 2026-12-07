"""Central parametric dimensions for the Teenage Engineering–inspired Boombox (in mm).

Coordinate convention:
  X: left (-X) to right (+X), centered at 0
  Y: front (-Y) to back (+Y), front face at Y = 0, flat back at Y = +depth
  Z: bottom (Z = 0) to top (Z = height)

Dimensions marked TBD are placeholder estimates until exact parts (switches,
OLED protector case, and torn-down Anker speaker chamber) are measured.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class BoomboxParams:
    # --- Main chunky body (Teenage Engineering proportions, fits 220mm+ beds;
    #     trim width to 176mm if printing on a 180mm A1 Mini bed) ---
    width: float = 186.0           # X: fits ~165mm Anker SoundCore A3102 chamber + walls
    depth: float = 62.0            # Y: front (0) to flat back (+depth)
    height: float = 136.0          # Z: bottom (0) to top of main slab
    wall: float = 3.2              # Thick toddler-proof shell wall
    back_plate_t: float = 3.2      # Flush flat back panel thickness
    corner_r: float = 10.0         # Crisp-yet-friendly outer corner radius (X-Z silhouette)
    front_chamfer: float = 2.2     # Signature Teenage Engineering crisp chamfer on front rim
    back_chamfer: float = 1.6      # Subtle chamfer on back rim

    # --- Integrated flush-back top carry handle ---
    include_handle: bool = True
    handle_rise: float = 26.0      # Extra height above main body
    handle_span: float = 128.0     # Outer width of handle arch
    handle_bar: float = 13.0       # Cross-section height of grip bar
    handle_leg_w: float = 16.0     # Width of handle legs
    handle_depth: float = 24.0     # Depth along Y (flush with back face so it lies flat!)

    # --- Upper Speaker Band (front face, across the top) ---
    grille_z_center: float = 105.0
    grille_w: float = 158.0        # Wide continuous dot-matrix grille across top
    grille_h: float = 36.0
    grille_recess: float = 1.0     # Crisp recessed bezel for grille zone
    grille_hole_d: float = 3.2     # Toddler-finger-proof perforation diameter
    grille_pitch_x: float = 5.6
    grille_pitch_z: float = 5.6

    # --- Middle Band: OLED Display + Power & Volume Toggles ---
    mid_z: float = 64.0            # Center Z for OLED + flanking toggles

    # 0.96" SSD1306 I2C OLED (TBD: measure exact Temu protector case)
    oled_window_w: float = 25.0    # Active glass viewing opening
    oled_window_h: float = 14.0
    oled_bezel_w: float = 42.0     # Outer recessed dark bezel around screen
    oled_bezel_h: float = 28.0
    oled_bezel_recess: float = 1.4
    oled_case_w: float = 31.0      # Internal cradle pocket for protector case
    oled_case_h: float = 31.0
    oled_case_d: float = 7.5

    # Flanking switches on middle band (Power on left, Volume 2-way toggle on right)
    switch_x_offset: float = 58.0  # Distance left/right of center
    power_hole_d: float = 12.2     # TBD: chunky latching toggle bushing
    vol_hole_d: float = 6.5        # TBD: momentary 2-way toggle bushing (M6)
    switch_well_d: float = 22.0    # Recessed protective collar around toggle
    switch_well_depth: float = 2.0

    # --- Bottom Band: 3 Chunky Momentary Push Buttons (Stop, Prev, Play/Next) ---
    btn_z: float = 27.0            # Center Z for transport button row
    btn_spacing: float = 46.0      # Center-to-center spacing (-46, 0, +46)
    btn_hole_d: float = 12.2       # TBD: momentary push button panel cutout
    btn_cap_d: float = 24.0        # Chunky recessed tactile button well / cap diameter
    btn_bay_w: float = 154.0       # Clean TE pill bay unifying the 3 buttons
    btn_bay_h: float = 34.0
    btn_bay_recess: float = 1.2

    # --- Internal layout ---
    speaker_bay_divider_z: float = 83.0  # Shelf separating upper speaker bay from electronics
    speaker_bay_depth: float = 44.0      # Internal depth reserved for Anker speaker box

    # --- Fasteners & tolerances ---
    m3_insert_d: float = 4.2       # Brass M3 heat-set insert bore
    m3_boss_d: float = 9.0         # Outer boss diameter around insert
    m3_clearance_d: float = 3.4    # Back plate screw clearance
    m3_csk_d: float = 6.4          # Countersink diameter (keeps back 100% flat)
    fit_clearance: float = 0.25    # Back plate perimeter clearance

    # --- Single USB-C charging port (right side near bottom, usable while lying flat) ---
    usbc_z: float = 20.0
    usbc_y_from_back: float = 14.0
    usbc_w: float = 10.5           # Horizontal along Y
    usbc_h: float = 5.0            # Vertical along Z


DEFAULT_PARAMS = BoomboxParams()
