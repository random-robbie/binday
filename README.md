# Bin Day Indicator

A 3D-printed smart display that tells you which wheelie bin goes out next Tuesday.
Two RGB LEDs inside the platform shine up through holes in the lid — green for the
garden/food bin, dim white for the grey general waste bin. An ESP8266 on your WiFi
auto-flips the display every Wednesday and serves a web UI for manual correction.

![Platform design](upward_led_design.png)

---

## Hardware

| Part | Detail |
|------|--------|
| Microcontroller | ESP8266 NodeMCU V2 |
| LEDs | 2× RGB LED modules with onboard resistors (common cathode) |
| Power | Micro-USB to any 5 V supply |

### Wiring

**LED 1 — Green bin**

| LED pin | NodeMCU pin | GPIO |
|---------|-------------|------|
| R | D1 | GPIO5 |
| G | D2 | GPIO4 |
| B | D5 | GPIO14 |
| GND | GND | — |

**LED 2 — Grey bin**

| LED pin | NodeMCU pin | GPIO | Note |
|---------|-------------|------|------|
| R | D6 | GPIO12 | |
| G | D7 | GPIO13 | |
| B | D0 | GPIO16 | ⚠ digital only — no PWM on GPIO16 |
| GND | GND | — | |

---

## Software

### Dependencies (Arduino Library Manager)

- **ESP8266** board package (Boards Manager URL: `http://arduino.esp8266.com/stable/package_esp8266com_index.json`)
- **NTPClient** by Fabrice Weinberg

### Setup

1. Copy `secrets.h.example` → `secrets.h` inside the `binday/` folder
2. Edit `secrets.h` with your WiFi credentials
3. Open `binday/binday.ino` in Arduino IDE
4. Board: **NodeMCU 1.0 (ESP-12E Module)**
5. Flash — the IP address prints to Serial Monitor on boot

`secrets.h` is gitignored and never committed.

### Web interface

Navigate to the device IP in any browser. The page shows both bins side by side;
the upcoming Tuesday's bin is highlighted. Two buttons let you correct the state
if the auto-flip ever drifts.

The display auto-flips every Wednesday — it checks once per minute and flips
exactly once per week, with the last-flip date stored in EEPROM so it survives
reboots.

---

## 3D Print Files

All source is in OpenSCAD (`bin_stage_upward_leds.scad`). Pre-exported STLs are
included for convenience but may lag behind the SCAD source.

| File | Part |
|------|------|
| `base_upward_leds.stl` | Main enclosure base |
| `lid_upward_leds.stl` | Lid with LED holes and bin guides |
| `letter_B/I/N/D/A/Y.stl` | Push-fit letters for front face |

### Key dimensions (v2 SCAD)

| Parameter | Value |
|-----------|-------|
| Overall footprint | 226 × 107 mm |
| Base height | 45 mm |
| ESP8266 pocket | 56 × 30 mm, 3-sided surround, open front |
| LED PCB slot | 2.4 mm groove, slides in from front |

### LED PCB holders

The base has two slide-in rail holders. Each holder has two parallel side rails
with a horizontal groove (2.4 mm) cut into the inner face. The PCB edges slide
into the grooves from the open front; the back wall acts as a hard stop. Remove
by sliding forward — no tools needed.

---

## How the schedule works

Wirral Council collects fortnightly on Tuesday, alternating green and grey bins.

- **Green bin week** → LED 1 glows green, LED 2 off
- **Grey bin week** → LED 2 glows dim warm white, LED 1 off
- Every **Wednesday** the display flips to show the upcoming Tuesday's bin
- Use the web UI to correct it once on first setup

---

## License

MIT
