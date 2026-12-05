"""
Bin Day Stage — single piece, open bottom, 40 mm tall for cable clearance.

Design intent
─────────────
• Stage sits on a shelf, bins placed on top.
• Two RGB LED modules slide in from underneath into rail holders; LED lens
  exits through the top plate and lights up through the bin above it.
• NodeMCU V3 (LoLin) clips into a 3-sided surround, hangs from top plate.
• USB cable routes freely from the open bottom — no wall cutouts needed.
• Walls are completely solid on all four sides.

Component measurements (from photos)
─────────────────────────────────────
  LED module PCB  : 20 × 10 mm, 1.6 mm thick
                    LED lens sits 15 mm from the header end (left)
                    Headers extend ~8 mm below PCB — fits in open bottom
  NodeMCU V3      : 58 × 32 mm PCB + ~8 mm USB overhang = 66 × 32 mm total
                    Tallest component (USB port): ~12 mm above PCB
                    With cables plugged in: ~25 mm clearance needed below board
"""

import build123d as bd
from cad import model

# ── Footprint (sized for two 240 L wheelie bins side by side) ────────────────
BIN_W   = 88        # each bin footprint width
BIN_D   = 77        # each bin footprint depth
BIN_SP  = 10        # gap between bins

STAGE_W = BIN_W * 2 + BIN_SP + 40    # 226 mm
STAGE_D = BIN_D + 30                   # 107 mm
STAGE_H = 40                           # taller for cable clearance
TOP_T   = 3                            # top plate
WALL_T  = 3                            # walls — solid, no holes

# ── LED module ────────────────────────────────────────────────────────────────
LED_PCB_W   = 20.0   # long axis (header → LED)
LED_PCB_D   = 10.0   # short axis
LED_PCB_T   = 1.6
LED_END_OFF = 15.0   # lens centre from LEFT (header) end of PCB → 5 mm from right
SLOT_CLR    = LED_PCB_T + 0.6          # 2.2 mm slot with tolerance
RAIL_W      = 3.0
RAIL_OVH    = 2.0
HOLDER_H    = 15                        # holder hangs 15 mm below top plate
LED_HOLE_D  = 10                        # hole in top plate

# LED lens positions in stage XY (each is at bin centre-X, near front of bin)
LED1_X = 20 + BIN_W / 2            # 64 mm — left bin
LED1_Y = 20                         # a little back from edge for cable room
LED2_X = 20 + BIN_W + BIN_SP + BIN_W / 2    # 162 mm — right bin
LED2_Y = 20

# ── ESP8266 NodeMCU V3 surround ───────────────────────────────────────────────
ESP_W   = 70     # long axis pocket (66 mm board + 4 mm tolerance)
ESP_D   = 36     # short axis pocket (32 mm board + 4 mm tolerance)
ESP_SH  = 28     # surround height — leaves 12 mm below for USB cable clearance
ESP_WT  = 2.5    # surround wall thickness

# ── Helpers ───────────────────────────────────────────────────────────────────
MIN3 = (bd.Align.MIN, bd.Align.MIN, bd.Align.MIN)
CEN  = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def led_rail_holder() -> bd.Shape:
    """
    U-channel holder hanging from the underside of the top plate.
    Local origin = LED lens position.  Holder hangs in -Z direction.
    PCB slides in from +Y (front face of holder is open toward +Y).
    Back wall (stop) is toward -Y.
    Groove is at the BOTTOM of each rail (accessible from the open bottom).
    """
    # PCB edges relative to LED lens at origin
    left  = -LED_END_OFF                 # = -15 mm
    right = left + LED_PCB_W             # = +5 mm
    front = -LED_PCB_D / 2              # = -5 mm   (open side)
    back  = front + LED_PCB_D           # = +5 mm

    # Rails
    rail_l = bd.Box(RAIL_W, LED_PCB_D, HOLDER_H, align=MIN3).move(
                 bd.Location((left - RAIL_W, front, 0)))
    rail_r = bd.Box(RAIL_W, LED_PCB_D, HOLDER_H, align=MIN3).move(
                 bd.Location((right, front, 0)))

    # Back stop wall
    stop = bd.Box(LED_PCB_W + 2 * RAIL_W, RAIL_W, HOLDER_H, align=MIN3).move(
               bd.Location((left - RAIL_W, front - RAIL_W, 0)))

    holder = rail_l + rail_r + stop

    # Grooves at bottom of each rail (slot_z = 0 from bottom of holder)
    groove_l = bd.Box(2.1, LED_PCB_D, SLOT_CLR, align=MIN3).move(
                   bd.Location((left - 2.1, front, 0)))
    groove_r = bd.Box(2.1, LED_PCB_D, SLOT_CLR, align=MIN3).move(
                   bd.Location((right, front, 0)))

    # Vertical channel for LED lens (centred at x=0, y=0)
    lens_ch = bd.Cylinder(LED_HOLE_D / 2, HOLDER_H + 0.2, align=CEN).move(
                  bd.Location((0, 0, -0.1)))

    holder = holder - groove_l - groove_r - lens_ch
    holder.label = "led_holder"
    return holder


def esp_surround() -> bd.Shape:
    """3-sided (back + left + right) surround, open toward +Y (front)."""
    back  = bd.Box(ESP_W + 2 * ESP_WT, ESP_WT, ESP_SH, align=MIN3)
    left  = bd.Box(ESP_WT, ESP_D + ESP_WT, ESP_SH, align=MIN3)
    right = bd.Box(ESP_WT, ESP_D + ESP_WT, ESP_SH, align=MIN3).move(
                bd.Location((ESP_W + ESP_WT, 0, 0)))
    s = back + left + right
    s.label = "esp_surround"
    return s


def bin_icon(depth: float = 1.4) -> bd.Shape:
    """Wheelie bin silhouette, centred at X=0 / Y=0 of its footprint."""
    body    = bd.Box(16, 18, depth, align=MIN3).move(bd.Location((-8, -9, 0)))
    lid_top = bd.Box(19, 2.5, depth, align=MIN3).move(bd.Location((-9.5, 9, 0)))
    handle  = bd.Box(7,  3,   depth, align=MIN3).move(bd.Location((-3.5, 11.5, 0)))
    wl = bd.Cylinder(2.5, depth, align=CEN).move(bd.Location((-4, -10, 0)))
    wr = bd.Cylinder(2.5, depth, align=CEN).move(bd.Location(( 4, -10, 0)))
    r1 = bd.Box(14, 1.2, depth, align=MIN3).move(bd.Location((-7, -6,  0)))
    r2 = bd.Box(14, 1.2, depth, align=MIN3).move(bd.Location((-7, -1,  0)))
    r3 = bd.Box(14, 1.2, depth, align=MIN3).move(bd.Location((-7,  4,  0)))
    return body + lid_top + handle + wl + wr + r1 + r2 + r3


def recycle_icon(depth: float = 1.4) -> bd.Shape:
    """Three-arrow recycling symbol, centred at origin, ~28 mm across."""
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
    """Single-piece bin day stage, 226 × 107 × 40 mm, open bottom."""

    # ── Outer shell ───────────────────────────────────────────────────────────
    stage = bd.Box(STAGE_W, STAGE_D, STAGE_H, align=MIN3)

    # Hollow out from bottom, leaving TOP_T ceiling and WALL_T sides
    cavity = bd.Box(
        STAGE_W - 2 * WALL_T,
        STAGE_D - 2 * WALL_T,
        STAGE_H - TOP_T + 1,
        align=MIN3,
    ).move(bd.Location((WALL_T, WALL_T, 0)))
    stage = stage - cavity

    # ── Top surface: LED holes (10 mm dia) + recess rings ────────────────────
    for lx, ly in [(LED1_X, LED1_Y), (LED2_X, LED2_Y)]:
        hole = bd.Cylinder(LED_HOLE_D / 2, TOP_T + 0.2, align=CEN).move(
                   bd.Location((lx, ly, STAGE_H - TOP_T - 0.1)))
        ring = bd.Cylinder((LED_HOLE_D + 6) / 2, 1.2, align=CEN).move(
                   bd.Location((lx, ly, STAGE_H - 1.2)))
        stage = stage - hole - ring

    # ── Top surface: debossed icons ───────────────────────────────────────────
    icon_z = STAGE_H - 1.4    # 1.4 mm deep into top face

    # Bin icon centred in left bin area, behind LED hole
    stage = stage - bin_icon(1.4).move(
                bd.Location((LED1_X, 50, icon_z)))

    # Recycling icon centred in right bin area
    stage = stage - recycle_icon(1.4).move(
                bd.Location((LED2_X, 50, icon_z)))

    # ── Top surface: bin position guides (raised rails) ──────────────────────
    # Start 1 mm below the top face so each piece overlaps the top-plate solid
    # → forces a true Boolean union rather than a coincident-face touch.
    # Net result: 2 mm visible above the top face, 1 mm embedded inside.
    GZ = STAGE_H - 1    # guide base z (1 mm into top plate)
    GH = 3              # guide height (1 mm inside + 2 mm above top face)
    for x0 in [20, 20 + BIN_W + BIN_SP]:
        # Side rails — full depth of bin minus front/back stub overlap
        for xw in [0, BIN_W - 2]:
            stage = stage + bd.Box(2, BIN_D, GH, align=MIN3).move(
                        bd.Location((x0 + xw, 8, GZ)))
        # Front and back stops
        for yv in [8, BIN_D + 8]:
            stage = stage + bd.Box(BIN_W, 2, GH, align=MIN3).move(
                        bd.Location((x0, yv, GZ)))

    # ── Underside: LED holders (hanging from top plate) ───────────────────────
    # Shift 1 mm above the cavity ceiling so the top of each holder overlaps
    # with the top-plate solid, forcing a true Boolean union (one body).
    for lx, ly in [(LED1_X, LED1_Y), (LED2_X, LED2_Y)]:
        h = led_rail_holder().move(
                bd.Location((lx, ly, STAGE_H - TOP_T - HOLDER_H + 1)))
        stage = stage + h

    # ── Underside: ESP surround (centred, open toward front) ─────────────────
    # Same 1 mm overlap trick for the surround.
    ex = STAGE_W / 2 - (ESP_W + 2 * ESP_WT) / 2    # 75.5 mm
    ey = STAGE_D / 2 - ESP_D / 2                    # 35.5 mm (back wall at ey)
    ez = STAGE_H - TOP_T - ESP_SH + 1

    stage = stage + esp_surround().move(bd.Location((ex, ey - ESP_WT, ez)))

    stage.label = "bin_stage"
    stage.color = "#1a3a2a"
    return stage


if __name__ == "__main__":
    bin_stage()
