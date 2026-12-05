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
| Microcontroller | ESP8266 NodeMCU V2 (ESP-12E) |
| LEDs | 2× RGB LED modules with onboard resistors (common cathode) |
| Power | Micro-USB to any 5 V supply |

---

## Wiring

### NodeMCU V2 pinout reference

```
                    USB
               ┌────┤├────┐
          RST  │ •      • │  TX
           A0  │ •      • │  RX
           D0  │ •      • │  D1   ← LED1 R
           D5  │ •      • │  D2   ← LED1 G
  LED2 B → D6  │ •      • │  D3
  LED2 G → D7  │ •      • │  D4
  LED2 R → D8  │ •      • │  GND  ← LED1 GND / LED2 GND
          3V3  │ •      • │  5V
               └──────────┘
         (D5 = LED1 B, on opposite side)
```

> Full NodeMCU V2 pinout: D0=GPIO16  D1=GPIO5  D2=GPIO4  D3=GPIO0
>                          D4=GPIO2   D5=GPIO14 D6=GPIO12 D7=GPIO13
>                          D8=GPIO15  RX=GPIO3  TX=GPIO1

---

### LED 1 — Green bin

| LED module pin | NodeMCU pin | GPIO | PWM |
|----------------|-------------|------|-----|
| R | D1 | GPIO5 | ✓ |
| G | D2 | GPIO4 | ✓ |
| B | D5 | GPIO14 | ✓ |
| GND | GND | — | — |

### LED 2 — Grey bin

| LED module pin | NodeMCU pin | GPIO | PWM |
|----------------|-------------|------|-----|
| R | D6 | GPIO12 | ✓ |
| G | D7 | GPIO13 | ✓ |
| B | D0 | GPIO16 | ✗ — digital on/off only |
| GND | GND | — | — |

> **Why no PWM on D0?** GPIO16 is wired to the ESP8266's deep-sleep wake circuit
> and does not have a hardware PWM timer. The blue channel on LED 2 is driven
> `HIGH`/`LOW` only. In practice this is fine — the grey bin colour uses low R and G
> values alongside a fully-on B, which reads as a dim warm white close enough to grey.

### LED module

Standard common-cathode RGB LED breakout with onboard current-limiting resistors
(the small PCB with three colour channels and one shared GND). No external resistors
needed. PCB dimensions: approximately 14.8 × 12 × 2 mm.

---

## Software

### Dependencies

Install via Arduino IDE Library Manager / Boards Manager:

| Package | Where |
|---------|-------|
| ESP8266 board support | Boards Manager → URL: `http://arduino.esp8266.com/stable/package_esp8266com_index.json` |
| NTPClient by Fabrice Weinberg | Library Manager |

### Setup

1. Copy `secrets.h.example` → `secrets.h` inside the `binday/` folder
2. Edit `secrets.h` with your WiFi credentials — it is gitignored and never committed
3. Open `binday/binday.ino` in Arduino IDE
4. Select board: **NodeMCU 1.0 (ESP-12E Module)**, port: your USB serial device
5. Upload — the assigned IP address prints to Serial Monitor (115200 baud) on boot

### EEPROM storage

Three bytes are written to EEPROM so state survives power cuts:

| Address | Content |
|---------|---------|
| 0 | `0` = green bin next, `1` = grey bin next |
| 1 | Low byte of last auto-flip epoch day |
| 2 | High byte of last auto-flip epoch day |

### Web interface

Navigate to the device IP in any browser. The page shows both wheelie bins side
by side; the upcoming Tuesday's bin is highlighted with a "NEXT TUESDAY" label.

Two correction buttons let you re-sync the state if it ever drifts:
- **Green went last → Grey is next**
- **Grey went last → Green is next**

The display auto-flips every Wednesday — it checks once per minute and only flips
once per week, using the stored epoch day to avoid double-flipping on restart.

Supports iOS "Add to Home Screen" (apple-mobile-web-app meta tags included).

---

## 3D Print Files

All source is in OpenSCAD (`bin_stage_upward_leds.scad`). Pre-exported STLs are
included for convenience; re-export from the SCAD if you change parameters.

| File | Part |
|------|------|
| `base_upward_leds.stl` | Main enclosure base |
| `lid_upward_leds.stl` | Lid with LED holes and bin guides |
| `letter_B.stl` … `letter_Y.stl` | Push-fit letters for front face (B I N D A Y) |

### Key dimensions

| Parameter | Value | Notes |
|-----------|-------|-------|
| Overall footprint | 226 × 107 mm | fits two standard wheelie bin bases |
| Base height | 45 mm | increased from v1's 25 mm for cable clearance |
| Wall thickness | 3 mm | |
| ESP8266 pocket | 56 × 30 mm interior | 3-sided surround, open front, 9 mm tall |
| LED PCB slot width | 2.4 mm | 2 mm PCB + 0.4 mm tolerance |
| LED PCB slot depth | 2 mm into 3.5 mm rail | 1.5 mm wall remains |
| Screw posts | M3, 10 mm dia | 6× — 4 corners + 2 mid-front/back |

### LED PCB slide-in holders

Each LED position has two parallel rails with a horizontal groove cut into their
inner faces. The PCB's long edges drop into those grooves; the back wall acts as a
hard stop. To insert or remove: slide the module in/out from the open front with
the lid off — no tools, no screws.

```
Top view of one holder (lid removed):

   ┌──┐           ┌──┐
   │  ├───────────┤  │   ← rails (3.5 mm walls)
   │  │  [PCB →]  │  │   ← 2.4 mm groove holds PCB edges
   │  ├───────────┤  │
   └──┘           └──┘
        ↑ back stop wall    ← open front (slide in/out)
```

### ESP8266 surround

A 3-sided frame (back + left + right, open at front) locates the NodeMCU board.
Drop it in from above. The rear USB slot in the base wall handles power cable
routing; GPIO wires route through floor channels to each LED holder.

---

## How the schedule works

Wirral Council collects fortnightly on Tuesday, alternating green and grey bins.

| When | Display |
|------|---------|
| Wednesday → following Tuesday | Shows the bin coming up **this** Tuesday |
| Each Wednesday | Auto-flips to the other bin |

- **Green bin week** → LED 1 glows green, LED 2 off
- **Grey bin week** → LED 2 glows dim warm white, LED 1 off
- Use the web UI correction buttons on first setup to sync with your actual schedule

---

## License

MIT
