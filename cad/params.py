"""Central parametric dimensions for the Boombox 3D-printable enclosure (in mm).

Dimensions marked TBD are placeholder estimates until exact parts (especially
the torn-down Anker speaker chamber and switches) are measured with calipers.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class BoomboxParams:
    # --- Overall enclosure (TBD: refine after Anker teardown) ---
    width: float = 190.0          # X: left-to-right
    depth: float = 68.0           # Y: front-to-back
    height: float = 115.0         # Z: bottom-to-top (excluding handle)
    wall: float = 3.2             # Thick toddler-proof shell wall
    corner_radius: float = 14.0   # Generous rounded outer corners
    edge_fillet: float = 5.0      # Front/back perimeter fillet

    # --- Integrated carry handle ---
    handle_height: float = 32.0   # Clear height above body
    handle_thickness: float = 14.0
    handle_opening_width: float = 95.0

    # --- 0.96" SSD1306 I2C OLED module (standard 4-pin PCB + protector case) ---
    # Typical bare PCB is ~27.3 x 27.8 mm; active viewing window ~24 x 13 mm.
    # Measure exact protector case outer dimensions before final print.
    oled_window_w: float = 24.5
    oled_window_h: float = 13.5
    oled_case_w: float = 30.0     # TBD: measure Temu protector case
    oled_case_h: float = 30.0     # TBD: measure Temu protector case
    oled_case_d: float = 7.0      # TBD: measure Temu protector case

    # --- Controls (TBD: measure exact switch bushings/threads) ---
    toggle_hole_d: float = 6.3    # Standard M6 mini toggle bushing (or 12.2 for full-size)
    push_hole_d: float = 12.2     # Typical 12mm panel-mount momentary push button
    power_hole_d: float = 12.2    # Chunky latching power toggle

    # --- Harvested Anker speaker assembly (TBD: measure after teardown) ---
    speaker_box_w: float = 155.0  # Placeholder for original SoundCore A3102 inner chamber
    speaker_box_h: float = 48.0
    speaker_box_d: float = 42.0
    driver_d: float = 40.0        # Typical ~40mm driver opening
    driver_spacing: float = 95.0  # Center-to-center distance between left/right drivers

    # --- Fasteners & tolerances ---
    m3_insert_d: float = 4.2      # Heat-set M3 brass insert hole diameter
    m3_clearance_d: float = 3.4   # M3 screw clearance hole
    fit_clearance: float = 0.25   # General 3D-print mating clearance

    # --- USB-C charging cutout (side/back) ---
    usbc_w: float = 10.5
    usbc_h: float = 5.0


DEFAULT_PARAMS = BoomboxParams()
