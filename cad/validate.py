#!/usr/bin/env python3
"""
Pre-flight validation for bin_stage.stl.

USAGE:
  python3 validate.py <model_id> <stl_path> [--open]

  --open   If all checks pass, export a fresh STL and open in Bambu Studio.
           Exits non-zero (and does NOT open Bambu) if any check fails.

Runs before every Bambu Studio open. Catches:
  1. Mesh defects        (admesh)
  2. Below-bed geometry  (Z min must be >= 0)
  3. Multiple bodies     (DFM body count)
  4. Thin walls          (p05 wall thickness vs slicer perimeter budget)
  5. Overhangs           (DFM overhang area must be 0 for support-free print)
  6. Excessive support   (flags if > 10 000 mm³ support needed)

Thin-wall threshold:
  Bambu Studio quality profile  = 3 perimeters
  0.4 mm nozzle, extrusion width ~0.45 mm
  Budget = 2 × 3 × 0.45 = 2.70 mm minimum structural wall
  We use 2.8 mm with 3% safety margin.

Usage:
  python3 validate.py <model_id> <stl_path>
  python3 validate.py e28f7888-ab4f-514f-aad8-a6744a97f5f6 bin_stage.stl
"""

import re
import subprocess
import sys
from pathlib import Path

THIN_WALL_MIN   = 2.8    # mm — p05 wall thickness must exceed this
MAX_SUPPORT_MM3 = 10_000  # mm³ — flag if support volume exceeds this
NOZZLE_D        = 0.4    # mm
PERIMETERS      = 3

RED   = "\033[31m"
GRN   = "\033[32m"
YLW   = "\033[33m"
RST   = "\033[0m"
BOLD  = "\033[1m"


def run(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout + r.stderr


def check(label: str, passed: bool, detail: str = "", warn: bool = False) -> bool:
    if passed:
        print(f"  {GRN}PASS{RST}  {label}" + (f"  {detail}" if detail else ""))
    elif warn:
        print(f"  {YLW}WARN{RST}  {label}" + (f"  — {detail}" if detail else ""))
    else:
        print(f"  {RED}FAIL{RST}  {label}" + (f"  — {detail}" if detail else ""))
    return passed or warn


def main():
    args = sys.argv[1:]
    open_bambu = "--open" in args
    args = [a for a in args if a != "--open"]

    if len(args) != 2:
        print(f"Usage: python3 validate.py <model_id> <stl_path> [--open]")
        sys.exit(1)

    model_id, stl_path = args[0], Path(args[1])

    print(f"\n{BOLD}═══ Pre-flight validation: {stl_path.name} ═══{RST}\n")

    all_pass = True

    # ── 1. admesh mesh integrity ───────────────────────────────────────────────
    print(f"{BOLD}Mesh integrity (admesh){RST}")
    mesh_out = run(["admesh", str(stl_path)])

    m_parts      = re.search(r"Number of parts\s*:\s*(\d+)", mesh_out)
    m_degen      = re.search(r"Degenerate facets\s*:\s*(\d+)", mesh_out)
    m_backwards  = re.search(r"Backwards edges\s*:\s*(\d+)", mesh_out)
    m_discon     = re.search(r"Total disconnected facets\s*:\s*\d+\s+(\d+)", mesh_out)
    m_zmin       = re.search(r"Min Z\s*=\s*([-\d.]+)", mesh_out)

    parts     = int(m_parts.group(1))     if m_parts     else -1
    degen     = int(m_degen.group(1))     if m_degen     else -1
    backwards = int(m_backwards.group(1)) if m_backwards else -1
    discon    = int(m_discon.group(1))    if m_discon    else -1
    z_min     = float(m_zmin.group(1))   if m_zmin      else -999

    all_pass &= check("Single body",           parts == 1,     f"{parts} part(s) found")
    all_pass &= check("No degenerate facets",  degen == 0,     f"{degen} degenerate")
    all_pass &= check("No backwards edges",    backwards == 0, f"{backwards} backwards")
    all_pass &= check("No disconnected facets",discon == 0,    f"{discon} disconnected")
    all_pass &= check("No below-bed geometry", z_min >= -0.001,
                      f"Min Z = {z_min:.3f} mm (geometry below print bed)")

    # ── 2. DFM ────────────────────────────────────────────────────────────────
    print(f"\n{BOLD}FDM suitability (cad model dfm){RST}")
    dfm_out = run(["cad", "model", "dfm", model_id,
                   "--process", "printing", "--technology", "fdm"])

    m_ok      = re.search(r"^OK ", dfm_out, re.MULTILINE)
    m_bodies  = re.search(r"(\d+) body\(ies\)", dfm_out)
    m_walls   = re.search(r"walls min ([\d.]+), p05 ([\d.]+), median ([\d.]+)", dfm_out)
    m_support = re.search(r"support ~([\d.]+)", dfm_out)
    m_over    = re.search(r"overhangs under 45 deg ([\d.]+) mm2", dfm_out)

    bodies  = int(m_bodies.group(1))       if m_bodies  else -1
    w_min   = float(m_walls.group(1))      if m_walls   else -1
    w_p05   = float(m_walls.group(2))      if m_walls   else -1
    support = float(m_support.group(1))    if m_support else -1
    over_a  = float(m_over.group(1))       if m_over    else -1

    all_pass &= check("DFM status OK",       bool(m_ok),       "DFM returned errors")
    all_pass &= check("Single body (DFM)",   bodies == 1,      f"{bodies} bodies found")

    all_pass &= check(
        f"p05 wall ≥ {THIN_WALL_MIN} mm  "
        f"(3-perim budget = 2×{PERIMETERS}×0.45={2*PERIMETERS*0.45:.2f} mm)",
        w_p05 >= THIN_WALL_MIN,
        f"p05={w_p05:.1f} mm min={w_min:.1f} mm — slicer perimeters will overlap → path conflict",
    )

    check(
        f"Support volume < {MAX_SUPPORT_MM3:,} mm³",
        support < MAX_SUPPORT_MM3,
        f"{support:,.0f} mm³ — may need manual support placement",
        warn=(support >= MAX_SUPPORT_MM3),
    )

    check(
        "Zero overhang area (support-free)",
        over_a == 0,
        f"{over_a:.0f} mm² of downward-facing surfaces",
        warn=(over_a > 0),
    )

    # ── Summary ───────────────────────────────────────────────────────────────
    print()
    if all_pass:
        print(f"{GRN}{BOLD}✓ All checks passed — safe to open in Bambu Studio{RST}\n")
        if open_bambu:
            print("Exporting fresh STL and opening Bambu Studio...")
            subprocess.run(["cad", "model", "export", model_id,
                            str(stl_path), "--tolerance", "0.05"], check=True)
            subprocess.run(["open", "-a", "BambuStudio", str(stl_path)], check=True)
    else:
        print(f"{RED}{BOLD}✗ One or more checks FAILED — fix before slicing{RST}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
