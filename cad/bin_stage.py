"""
Bin Day Stage v5 — built directly in FDM print orientation.

z=0 = top plate (icons, LED holes) — this face goes on the print bed.
z=40 = open bottom — printed last, stays open for electronics access.

Root cause of previous path conflict: ESP fins were 2.5mm thick.
Bambu Studio 3-perimeter mode (3 × 0.45mm × 2 sides = 2.7mm) overshot
the fin width, causing perimeter paths to overlap at ~layer 26.
Fixed by using ESP_WT = 3.5mm to match the outer wall and LED rail thickness.

Also eliminated the mirror() operation which introduced mesh precision noise,
and all below-z=0 cutout overhangs.
"""

import build123d as bd
from cad import model

BIN_W   = 88
BIN_D   = 77
BIN_SP  = 10

STAGE_W = BIN_W * 2 + BIN_SP + 40    # 226 mm
STAGE_D = BIN_D + 30                   # 107 mm
STAGE_H = 40
TOP_T   = 3
WALL_T  = 3

LED_PCB_W   = 20.0
LED_PCB_D   = 10.0
LED_PCB_T   = 1.6
LED_END_OFF = 15.0
SLOT_CLR    = LED_PCB_T + 0.6     # 2.2 mm
RAIL_W      = 3.0
HOLDER_D    = LED_PCB_D + RAIL_W  # 13 mm
HOLDER_W    = LED_PCB_W + 2 * RAIL_W  # 26 mm
LED_HOLE_D  = 7

LED1_X = 20 + BIN_W / 2
LED1_Y = 20
LED2_X = 20 + BIN_W + BIN_SP + BIN_W / 2
LED2_Y = 20

ESP_W   = 70
ESP_D   = 36
ESP_SH  = 28
ESP_WT  = 3.5   # was 2.5 — 3-perimeter mode needs ≥ 2×3×0.45 = 2.7 mm; use 3.5 mm
ESP_X   = STAGE_W / 2 - ESP_W / 2 - ESP_WT    # 73.5 mm
ESP_Y   = STAGE_D / 2 - ESP_D / 2             # 35.5 mm

MIN3 = (bd.Align.MIN, bd.Align.MIN, bd.Align.MIN)
CEN  = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def bin_icon(depth: float = 1.4) -> bd.Shape:
    body    = bd.Box(16, 18, depth, align=MIN3).move(bd.Location((-8, -9, 0)))
    lid_top = bd.Box(19, 2.5, depth, align=MIN3).move(bd.Location((-9.5, 9, 0)))
    handle  = bd.Box(7, 3, depth, align=MIN3).move(bd.Location((-3.5, 11.5, 0)))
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
    stage = bd.Box(STAGE_W, STAGE_D, STAGE_H, align=MIN3)

    # Cavity starts at z=TOP_T so top plate (z=0–TOP_T) stays solid on the bed.
    # +1 overshoot toward open bottom (z=40) keeps the cut clean.
    cavity = bd.Box(
        STAGE_W - 2 * WALL_T,
        STAGE_D - 2 * WALL_T,
        STAGE_H - TOP_T + 1,
        align=MIN3,
    ).move(bd.Location((WALL_T, WALL_T, TOP_T)))

    COL_H = STAGE_H
    for lx, ly in [(LED1_X, LED1_Y), (LED2_X, LED2_Y)]:
        px = lx - LED_END_OFF - RAIL_W
        py = ly - LED_PCB_D / 2 - RAIL_W
        stop   = bd.Box(HOLDER_W, RAIL_W, COL_H, align=MIN3).move(bd.Location((px, py, 0)))
        rail_l = bd.Box(RAIL_W, HOLDER_D, COL_H, align=MIN3).move(bd.Location((px, py, 0)))
        rail_r = bd.Box(RAIL_W, HOLDER_D, COL_H, align=MIN3).move(bd.Location((px + LED_PCB_W + RAIL_W, py, 0)))
        cavity = cavity - stop - rail_l - rail_r

    esp_back  = bd.Box(ESP_W + 2 * ESP_WT, ESP_WT, COL_H, align=MIN3).move(bd.Location((ESP_X, ESP_Y - ESP_WT, 0)))
    esp_left  = bd.Box(ESP_WT, ESP_D + ESP_WT, COL_H, align=MIN3).move(bd.Location((ESP_X, ESP_Y - ESP_WT, 0)))
    esp_right = bd.Box(ESP_WT, ESP_D + ESP_WT, COL_H, align=MIN3).move(bd.Location((ESP_X + ESP_W + ESP_WT, ESP_Y - ESP_WT, 0)))
    cavity = cavity - esp_back - esp_left - esp_right

    stage = stage - cavity

    # PCB slots open toward z=STAGE_H (the open bottom in usage orientation).
    for lx, ly in [(LED1_X, LED1_Y), (LED2_X, LED2_Y)]:
        slot = bd.Box(LED_PCB_W + 0.4, LED_PCB_D + 0.4, SLOT_CLR + 1, align=MIN3).move(
                   bd.Location((lx - LED_END_OFF, ly - LED_PCB_D / 2, STAGE_H - SLOT_CLR)))
        stage = stage - slot

    # ESP pocket opens toward z=STAGE_H.
    esp_pocket = bd.Box(ESP_W + 1, ESP_D + 1, ESP_SH + 1, align=MIN3).move(
                     bd.Location((ESP_X + ESP_WT - 0.5, ESP_Y - 0.5, STAGE_H - ESP_SH)))
    stage = stage - esp_pocket

    # LED holes from z=0 (bed face) through top plate; +1 ensures clean cut into cavity.
    for lx, ly in [(LED1_X, LED1_Y), (LED2_X, LED2_Y)]:
        hole = bd.Cylinder(LED_HOLE_D / 2, TOP_T + 1, align=CEN).move(
                   bd.Location((lx, ly, 0)))
        ring = bd.Cylinder((LED_HOLE_D + 6) / 2, 1.2, align=CEN).move(
                   bd.Location((lx, ly, 0)))
        stage = stage - hole - ring

    # Icons debossed from z=0 (the bed face = display surface in usage orientation).
    stage = stage - bin_icon(1.4).move(bd.Location((LED1_X, 50, 0)))
    stage = stage - recycle_icon(1.4).move(bd.Location((LED2_X, 50, 0)))

    stage.label = "bin_stage"
    stage.color = "#1a3a2a"
    return stage


if __name__ == "__main__":
    bin_stage()
