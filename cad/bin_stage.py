"""
Bin Day Stage v5 — floating-island root cause fixed.

Root cause of all previous floating-cantilever errors
──────────────────────────────────────────────────────
The LED holder columns and ESP surround walls ran full height (z=0→40) but
were DISCONNECTED from the outer walls at z=0. At the first layer the slicer
sees an outer rectangular frame PLUS several isolated internal islands. No
amount of mirroring fixes this — it just rotates the same disconnected solid.

Fix
───
Four full-height floor ribs punched from the cavity, filling the gaps between
each internal feature and the front outer wall (y=0→3):

  LED1 rib : x=46→72, y=3→12 — bridges LED1 holder front face to front wall
  LED2 rib : x=144→170, y=3→12 — same for LED2
  ESP-L rib: x=75.5→78, y=3→33 — bridges ESP left wall to front wall
  ESP-R rib: x=148→150.5, y=3→33 — bridges ESP right wall to front wall

After subtracting the modified cavity, every internal feature connects through
one of these ribs to the outer wall frame. No mirror needed: z=0 (open bottom)
is the correct bed face and all features are grounded at every layer.

Check: cad model dfm "$ID" --process printing --technology fdm
"""

import build123d as bd
from cad import model

# ── Footprint ─────────────────────────────────────────────────────────────────
BIN_W   = 88
BIN_D   = 77
BIN_SP  = 10

STAGE_W = BIN_W * 2 + BIN_SP + 40    # 226 mm
STAGE_D = BIN_D + 30                   # 107 mm
STAGE_H = 40                           # 40 mm — ample cable clearance
TOP_T   = 3
WALL_T  = 3
COL_H   = STAGE_H                      # all internal features run full height

# ── LED module ────────────────────────────────────────────────────────────────
LED_PCB_W   = 20.0
LED_PCB_D   = 10.0
LED_PCB_T   = 1.6
LED_END_OFF = 15.0           # lens is 15 mm from header end of PCB
SLOT_CLR    = LED_PCB_T + 0.6   # 2.2 mm PCB slot height
RAIL_W      = 3.0
HOLDER_D    = LED_PCB_D + RAIL_W        # 13 mm — column depth (y)
HOLDER_W    = LED_PCB_W + 2 * RAIL_W   # 26 mm — column width (x)
LED_HOLE_D  = 7

LED1_X = 20 + BIN_W / 2                           # 64 mm
LED1_Y = 20
LED2_X = 20 + BIN_W + BIN_SP + BIN_W / 2         # 162 mm
LED2_Y = 20

# ── ESP8266 NodeMCU V3 ────────────────────────────────────────────────────────
ESP_W   = 70     # pocket interior width
ESP_D   = 36     # pocket interior depth
ESP_SH  = 28     # pocket depth from bottom
ESP_WT  = 2.5    # surround wall thickness

ESP_X = STAGE_W / 2 - ESP_W / 2 - ESP_WT   # 75.5 mm
ESP_Y = STAGE_D / 2 - ESP_D / 2            # 35.5 mm

# ── Helpers ───────────────────────────────────────────────────────────────────
MIN3 = (bd.Align.MIN, bd.Align.MIN, bd.Align.MIN)
CEN  = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def bin_icon(depth: float = 1.4) -> bd.Shape:
    body    = bd.Box(16, 18, depth, align=MIN3).move(bd.Location((-8, -9, 0)))
    lid_top = bd.Box(19, 2.5, depth, align=MIN3).move(bd.Location((-9.5, 9, 0)))
    handle  = bd.Box(7,  3,   depth, align=MIN3).move(bd.Location((-3.5, 11.5, 0)))
    wl = bd.Cylinder(2.5, depth, align=CEN).move(bd.Location((-4, -10, 0)))
    wr = bd.Cylinder(2.5, depth, align=CEN).move(bd.Location(( 4, -10, 0)))
    for dy in [-6, -1, 4]:
        body = body + bd.Box(14, 1.2, depth, align=MIN3).move(bd.Location((-7, dy, 0)))
    return body + lid_top + handle + wl + wr


def recycle_icon(depth: float = 1.4) -> bd.Shape:
    def arrow():
        shaft = bd.Box(3.5, 10, depth, align=MIN3).move(bd.Location((-1.75, 2, 0)))
        pts   = [(0, 15), (-5, 10), (5, 10)]
        face  = bd.Face(bd.Wire([
            bd.Edge.make_line(bd.Vector(*pts[0], 0), bd.Vector(*pts[1], 0)),
            bd.Edge.make_line(bd.Vector(*pts[1], 0), bd.Vector(*pts[2], 0)),
            bd.Edge.make_line(bd.Vector(*pts[2], 0), bd.Vector(*pts[0], 0)),
        ]))
        return shaft + bd.extrude(face, depth)
    sym = None
    for deg in [0, 120, 240]:
        a = arrow().move(bd.Location((0, 11, 0))).rotate(bd.Axis.Z, deg)
        sym = a if sym is None else sym + a
    return sym


@model
def bin_stage():
    # ── Step 1: solid block ───────────────────────────────────────────────────
    stage = bd.Box(STAGE_W, STAGE_D, COL_H, align=MIN3)

    # ── Step 2: cavity with internal features punched out ────────────────────
    cavity = bd.Box(
        STAGE_W - 2 * WALL_T,
        STAGE_D - 2 * WALL_T,
        COL_H - TOP_T + 1,          # +1 so bottom face is open
        align=MIN3,
    ).move(bd.Location((WALL_T, WALL_T, 0)))

    for lx, ly in [(LED1_X, LED1_Y), (LED2_X, LED2_Y)]:
        px = lx - LED_END_OFF - RAIL_W   # x of holder left edge
        py = ly - LED_PCB_D / 2 - RAIL_W  # y of back stop front face (= 12)

        stop   = bd.Box(HOLDER_W, RAIL_W, COL_H, align=MIN3).move(bd.Location((px, py, 0)))
        rail_l = bd.Box(RAIL_W, HOLDER_D, COL_H, align=MIN3).move(bd.Location((px, py, 0)))
        rail_r = bd.Box(RAIL_W, HOLDER_D, COL_H, align=MIN3).move(
                     bd.Location((px + LED_PCB_W + RAIL_W, py, 0)))

        # Floor rib: fills the gap from front outer wall (y=WALL_T=3) to the
        # holder's back-stop front face (y=py=12). Full height so the holder is
        # topologically grounded to the outer frame at every layer.
        rib = bd.Box(HOLDER_W, py - WALL_T, COL_H, align=MIN3).move(
                  bd.Location((px, WALL_T, 0)))

        cavity = cavity - stop - rail_l - rail_r - rib

    # ESP surround walls
    esp_back  = bd.Box(ESP_W + 2 * ESP_WT, ESP_WT, COL_H, align=MIN3).move(
                    bd.Location((ESP_X, ESP_Y - ESP_WT, 0)))
    esp_left  = bd.Box(ESP_WT, ESP_D + ESP_WT, COL_H, align=MIN3).move(
                    bd.Location((ESP_X, ESP_Y - ESP_WT, 0)))
    esp_right = bd.Box(ESP_WT, ESP_D + ESP_WT, COL_H, align=MIN3).move(
                    bd.Location((ESP_X + ESP_W + ESP_WT, ESP_Y - ESP_WT, 0)))

    # ESP floor ribs: extend each side wall from front outer wall (y=3) to the
    # ESP back wall (y=ESP_Y-ESP_WT=33), grounding them at z=0.
    esp_rib_depth = (ESP_Y - ESP_WT) - WALL_T   # = 30 mm
    esp_rib_l = bd.Box(ESP_WT, esp_rib_depth, COL_H, align=MIN3).move(
                    bd.Location((ESP_X, WALL_T, 0)))
    esp_rib_r = bd.Box(ESP_WT, esp_rib_depth, COL_H, align=MIN3).move(
                    bd.Location((ESP_X + ESP_W + ESP_WT, WALL_T, 0)))

    cavity = cavity - esp_back - esp_left - esp_right - esp_rib_l - esp_rib_r

    stage = stage - cavity

    # ── Step 3: PCB slots (enter from open bottom, y direction) ──────────────
    for lx, ly in [(LED1_X, LED1_Y), (LED2_X, LED2_Y)]:
        slot = bd.Box(LED_PCB_W + 0.4, LED_PCB_D + 0.4, SLOT_CLR + 1, align=MIN3).move(
                   bd.Location((lx - LED_END_OFF, ly - LED_PCB_D / 2, -0.5)))
        stage = stage - slot

    # ── Step 4: ESP pocket (open bottom, 3-sided surround) ───────────────────
    esp_pocket = bd.Box(ESP_W + 1, ESP_D + 1, ESP_SH + 0.5, align=MIN3).move(
                     bd.Location((ESP_X + ESP_WT - 0.5, ESP_Y - 0.5, -0.5)))
    stage = stage - esp_pocket

    # ── Step 5: LED lens holes through top plate ──────────────────────────────
    for lx, ly in [(LED1_X, LED1_Y), (LED2_X, LED2_Y)]:
        hole = bd.Cylinder(LED_HOLE_D / 2, TOP_T + 2, align=CEN).move(
                   bd.Location((lx, ly, COL_H - TOP_T - 0.5)))
        ring = bd.Cylinder((LED_HOLE_D + 6) / 2, 1.2, align=CEN).move(
                   bd.Location((lx, ly, COL_H - 1.2)))
        stage = stage - hole - ring

    # ── Step 6: icons debossed into top face ─────────────────────────────────
    stage = stage - bin_icon(1.4).move(bd.Location((LED1_X, 50, COL_H - 1.4)))
    stage = stage - recycle_icon(1.4).move(bd.Location((LED2_X, 50, COL_H - 1.4)))

    stage.label = "bin_stage"
    stage.color = "#1a3a2a"
    return stage


if __name__ == "__main__":
    bin_stage()
