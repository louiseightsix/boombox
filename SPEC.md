# Boombox — High-Level Specification

A rugged, portable, 3D-printed MP3 music player built for a 2.5-year-old, reusing acoustic hardware from an old Anker Bluetooth speaker and featuring tactile controls, a small OLED display, single-port USB-C charging, and Wi-Fi song uploads.

---

## 1. Goals & Design Principles

- **Toddler-first usability (age 2.5+):** Instant boot (~1s), direct tactile controls with immediate audio feedback, no nested menus required to play music, and safe to switch off abruptly mid-song without corrupting storage.
- **Built to be dropped:** Thick 3D-printed shell, rounded edges, recessed protected screen, M3 fasteners/heat-set inserts (no pop-open snap-fits), and no swallowable/removable small parts.
- **Ear-safe:** Software-enforced maximum volume ceiling.
- **Low parent friction:** Single USB-C port to charge the whole unit, and Wi-Fi web upload so songs can be added or swapped from a phone/laptop without opening the case.
- **Grow-with-him UI:** Iconic/visual feedback for a 2.5-year-old now, with readable track titles as he gets older.

---

## 2. User Experience & Controls

### Physical Controls & Front-Face Layout
All controls, display, and speakers sit on the **front face** with a completely flat back so it can sit upright or lie flat on the floor. Styled with a **chunky Teenage Engineering industrial vibe** (clean geometric grid, crisp chamfers, dot-matrix speaker grille across the top, display and controls underneath):

| Control | Hardware | Action |
| :--- | :--- | :--- |
| **Power** | Chunky latching toggle switch (SPST) | Hard power On/Off (toddler-operable) |
| **Volume Down / Up** | Momentary 2-way toggle `(ON)-OFF-(ON)` | Flick (or hold) to step volume down/up within a parent-configured max cap |
| **Prev** | Momentary push switch | Immediately jump to previous track and play |
| **Play / Next** | Momentary push switch | Play if stopped/paused; skip to next track if already playing *(or short press Play/Next, long press Playlist)* |
| **Stop** | Momentary push switch | Stop/pause playback |

### Interaction Rules
- **Immediate playback:** Flipping power on resumes the last track (or starts track 1) right away. Pressing **Prev** or **Play/Next** responds immediately—no "scroll then confirm" step.
- **Parent Wi-Fi Upload trigger:** Hold a hidden combo (e.g., hold **Stop + Play/Next** for 4 seconds, or hold **Stop** while flipping power on) to enter Wi-Fi Upload Mode.
- **Idle power saving:** Dim/turn off the OLED after ~30–60s of no button presses (wakes on any input). Automatically enter deep sleep if paused for 15 minutes so a forgotten power switch does not drain the battery dead (wakes by cycling power or pressing Play).

### Display UI (`0.96" 128×64` Monochrome OLED)
Driven via `u8g2` over I2C:
- **Top bar:** Play/Pause icon, current playlist/track index (e.g., `3/14`), volume level indicator, battery gauge.
- **Main area:** Big recognizable pixel-art icon for the current playlist/song (e.g., train, star, dinosaur, music note) alongside scrolling track title.
- **Transient overlays:** Large volume bar for ~1.5s when adjusting volume; low-battery warning icon.
- **Wi-Fi Upload screen:** Displays Wi-Fi status, local URL (`http://boombox.local`) and IP address, and upload progress/count.

---

## 3. Music Storage & Wi-Fi Management

- **Backing storage:** Internal microSD card (FAT32, e.g., 8–32 GB) connected to the microcontroller over SPI. *(On-chip flash is too small for a music library, so an internal microSD provides gigabytes of space while remaining completely inaccessible to a toddler.)*
- **Library layout:** Simple folder-based playlists on the SD card (e.g., `/01_Favorites/`, `/02_Bedtime/`, `/03_Stories/`), supporting standard `.mp3` files (sorted alphabetically/numerically, reading ID3 titles if present and falling back to filenames).
- **Wi-Fi Upload Mode (on-demand only):**
  - Wi-Fi stays **completely off** during normal playback for maximum battery life and zero RF/audio noise.
  - When triggered by the parent button combo, the device connects to home Wi-Fi (or starts a fallback hotspot, e.g., `Boombox-Setup`, if home Wi-Fi is unreachable).
  - Serves a lightweight mobile-friendly web UI (`http://boombox.local` via mDNS + IP shown on the OLED) supporting:
    - Drag-and-drop MP3 upload and track deletion
    - Playlist/folder organization
    - Settings: max volume limit, idle sleep timeout, Wi-Fi credentials
    - Status: battery level & SD card free space
  - Exits Upload Mode via button press or power cycle.

---

## 4. Hardware Architecture

### Confirmed Components (On Hand / Ordered)
- **Microcontroller:** Classic **ESP32** (`ESP32-WROOM-32`, on hand) — instant boot (~1s), built-in Wi-Fi, hardware I2S/SPI/I2C, safe against hard power loss.
- **Display:** `0.96"` 128×64 OLED module, `SSD1306` controller, 4-pin soldered **I2C** (`VCC`, `GND`, `SCL`, `SDA`), with included protector case (on hand).
- **Storage:** SPI microSD card module (on hand) *(note: check if it has an onboard 5V→3.3V regulator + level shifter—if so, power `VCC` from `5V`/`VIN` rather than `3.3V` to avoid mount failures; bare passive breakouts run on `3.3V`)*.
- **Audio Amp:** 2× **`MAX98357A`** I2S 3W Class-D mono amp boards (HiLetgo 3-pack ordered — 2 installed, 1 spare). Both share ESP32 I2S pins (`BCLK`, `LRC`, `DOUT`); each drives one harvested Anker speaker directly (BTL outputs — keep speaker `-` isolated from `GND`).
- **Power / Charging:** **USB-C 5V 2A Lithium Charger + Boost Power Module** (5-pack ordered; IP5306/MH-CD42 class — 2.4A USB-C charge, 5V 2A boost, integrated BMS protection, pass-through charge/discharge, low-load auto-shutoff).
  - *Wiring note:* Keep battery permanently wired to `B+`/`B-` so USB-C charging works even when the boombox is switched off. Bench-test whether `5V OUT` auto-wakes on load or needs a brief `KEY`-to-`GND` pulse when integrating the chunky On/Off switch.
- **Switches:** Momentary 2-way toggle switch (Volume), 3× momentary push switches (`Stop`, `Prev`, `Play/Next`), plus a chunky latching On/Off toggle switch (Power) (on hand).
- **Speaker Donor:** Original Anker SoundCore (`A3102` / `A3105`, 3.5mm AUX + Micro-USB) (on hand — harvesting drivers + sealed acoustic chamber).
- **Enclosure:** Custom 3D-printed case (Teenage Engineering chunky style, centered top handle, flat back).

### Remaining Components Needed (Pending Anker Teardown)
- **Battery:** 1S Li-ion cell/pack (reusing Anker 18650 pack if it tests healthy, or a fresh 18650 cell).
- **Misc:** MicroSD card (FAT32, e.g. 8–32 GB), M3 brass heat-set inserts + countersunk M3 screws.

### Draft Classic ESP32 Pinout
*(Avoids flash pins `6–11`, strapping pins `0/2/12/15`, and ADC2 Wi-Fi conflicts.)*

| Peripheral | Signals | Suggested GPIOs | Notes |
| :--- | :--- | :--- | :--- |
| **OLED (`SSD1306`)** | SDA / SCL | `21` / `22` | Standard hardware I2C (`u8g2`) |
| **MicroSD (VSPI)** | SCK / MISO / MOSI / CS | `18` / `19` / `23` / `5` | Standard VSPI bus |
| **I2S Audio** | LRC / BCLK / DOUT | `25` / `26` / `27` | Drives `MAX98357A` or `PCM5102A` |
| **Transport Buttons** | Stop / Prev / Play-Next | `32` / `33` / `14` | `INPUT_PULLUP`, active-low to GND |
| **Volume Toggle** | Vol+ / Vol- | `16` / `17` *(or `13` / `4`)* | `INPUT_PULLUP` *(use `13`/`4` if board has PSRAM)* |
| **Battery Sense** *(opt)* | VBAT divider | `34` | ADC1 input-only (works with Wi-Fi on) |
| **Power Switch** | On / Off | *(inline hardware)* | Hard power toggle on battery/supply rail |

### Deferred: Audio & Power (Pending Anker Teardown)
Final audio amplification, battery reuse, and charging circuitry will be chosen after inspecting the inside of the Anker speaker.

#### Candidate Paths
1. **Path A — Harvest Speakers + Acoustic Chamber (Preferred if feasible):**
   - Extract the Anker's speaker driver(s) and—crucially—its sealed inner plastic acoustic chamber + passive radiator (which give the speaker its bass/tone), discarding the sticky outer silicone shell and Anker PCB.
   - Drive the raw driver(s) from a small I2S Class-D amp (e.g., `MAX98357A` mono or a stereo pair).
   - Power everything from one unified 1S Li-ion battery (reusing the Anker's cell if healthy, or a fresh protected 18650) + a single USB-C charging/power-path module.
   - *Why preferred:* Avoids Anker auto-shutoff timers, soft power buttons, loud Bluetooth startup chimes, and ground-loop noise.
2. **Path B — Reuse Anker PCB via 3.5mm AUX:**
   - Feed an I2S DAC (e.g., `PCM5102A`) into the Anker's 3.5mm AUX input.
   - Requires working around the Anker's soft power button, auto-sleep behavior, shared-ground audio hum, and single-port charging integration.

#### Anker Teardown Inspection Checklist
*(Likely original **Anker SoundCore [A3102]** or **SoundCore 2 [A3105]**—both have 3.5mm AUX + Micro-USB and sticky rubberized shells. Note that Anker typically hides the case screws behind the glued-on front metal grille.)*

When opening the Anker speaker, check and record:
- [ ] **Exact model number** (printed on the underside/housing — likely `A3102` or `A3105`)
- [ ] **Acoustic housing:** Does the inner sealed speaker chamber + bass port/passive radiator separate cleanly from the perished outer silicone/shell? Measure outer dimensions for CAD.
- [ ] **Drivers:** Number of drivers and exact impedance/size (typically dual 4 Ω drivers — 3 W each on original SoundCore `A3102`, 6 W each on SoundCore 2 `A3105`).
- [ ] **Battery:** Cell type (typically a 1S2P 18650 pack, ~4400–5200 mAh), nominal voltage, resting voltage, physical condition (no swelling/damage), and whether it has an integrated protection board (BMS).
- [ ] **Charging/PCB:** Existing Micro-USB charging board — likely best replaced with a fresh USB-C charging/power-path module for single-port USB-C charging.

---

## 5. Enclosure & Mechanical Design (3D Printed)

- **Form factor:** Compact portable boombox with an integrated top carry handle and wide stable base.
- **Screen protection:** Mount the 0.96" OLED inside its protector case, recessed behind the front faceplate (optionally behind a thin clear acrylic/polycarbonate window for drop/impact protection).
- **Control mounting:** Recessed or collared panel mounts for the toggle and push switches so drops land on the case perimeter rather than snapping switch levers.
- **Fastening:** Brass heat-set inserts + M3 screws on the back panel; no glued-shut assemblies (for repairability) and no weak snap-fits.
- **Acoustic design:** Preserve or replicate an airtight chamber behind the harvested speaker driver(s) and passive radiator; integrate a toddler-finger-proof 3D-printed speaker grille.
- **Charging port:** Single recessed USB-C port on the side/back for charging.

---

## 6. Firmware & Software Stack

- **Toolchain:** PlatformIO (Arduino framework targeting classic ESP32, no PSRAM required).
- **Key Libraries:**
  - **Display:** `u8g2` (I2C `SSD1306` 128×64)
  - **Audio:** `ESP8266Audio` *(or `arduino-audio-tools` + `libhelix`)* — low-RAM MP3 decoding from SD card to I2S (~30–40 KB RAM, ideal for non-PSRAM classic ESP32; avoids `ESP32-audioI2S` v3.x's PSRAM requirement)
  - **Storage & Config:** `SD` (FAT32 MP3 files) + ESP32 `Preferences` (NVS for persisting last track, volume, Wi-Fi config, and max-volume cap with throttled writes)
  - **Wi-Fi Upload:** `WiFi` + `ESPmDNS` + `WebServer` (active only in Upload Mode, keeping RAM headroom clean during playback)
- **High-Level State Machine:**
  - `BOOT` → mount SD, load NVS state, init OLED & audio (~1s) → `PLAYING`
  - `PLAYING` ↔ `PAUSED` (via Play/Pause button)
  - `PAUSED` (idle > 15 min) → `DEEP_SLEEP`
  - `ANY` (parent combo) → `WIFI_UPLOAD` (stops playback, starts Wi-Fi + web server)

---

## 7. Open Decisions & Next Steps

1. **Tear down the Anker speaker** and complete the inspection checklist in Section 4.
2. **Lock down the BOM:** Select exact ESP32/ESP32-S3 dev board, audio amp/DAC, battery, and single-port USB-C charging/power-path module.
3. **Breadboard prototype:** Wire ESP32 + 0.96" I2C OLED + microSD + switches + amp and verify `u8g2` rendering, MP3 playback, and Wi-Fi upload.
4. **Firmware MVP:** Implement playback controls, NVS state persistence, volume cap, idle sleep, and the Wi-Fi upload web UI.
5. **CAD & 3D print enclosure:** Design around measured speaker chamber, OLED module, switches, and battery; test-fit and assemble.
