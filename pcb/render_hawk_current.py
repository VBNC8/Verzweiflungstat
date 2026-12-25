#!/usr/bin/env python3
"""Render the latest provisional board for a placement review."""

import argparse
import csv
import math
from pathlib import Path

import pcbnew
from PIL import Image, ImageDraw, ImageFont

from build_hawk_placement import outline
from build_hawk_selector import PAD_NETS
from hawk_placement_data import ALPS, CONTROLLER, KEYS, POWER, RESET


HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--routing", action="store_true", help="show the experimental routed board")
parser.add_argument("--right", action="store_true", help="show the right assembly")
parser.add_argument("--power", action="store_true", help="show power-routing experiment")
args = parser.parse_args()
if (args.right or args.power) and not args.routing:
    parser.error("--right and --power require --routing")
board_file = ("hawk-power-routing.kicad_pcb" if args.power else
              "hawk-routing-experiment.kicad_pcb" if args.routing else "hawk-selector-review.kicad_pcb")
board = pcbnew.LoadBoard(str(HERE / board_file))
if board is None:
    raise ValueError("Cannot load selector review board")
footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
if "JSEL" not in footprints or "JALPS" not in footprints:
    raise ValueError("Expected the latest selector and Alps review")

image = Image.new("RGB", (1920, 1700), "#edf2f6")
draw = ImageDraw.Draw(image)
bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
title = ImageFont.truetype(bold, 32)
heading = ImageFont.truetype(bold, 22)
body = ImageFont.truetype(regular, 19)
small = ImageFont.truetype(regular, 14)
points = outline()
with (HERE / "hawk-step-case-holes-reference.csv").open(newline="", encoding="ascii") as f:
    holes = [(float(row["x_mm"]), float(row["y_mm"])) for row in csv.DictReader(f)]


def mm(value):
    return pcbnew.ToMM(value)


def panel(left, top, width, height, bounds, *, underside=False, labels=False):
    canvas = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(canvas)
    minx, maxx, miny, maxy = bounds
    scale = min((width - 30) / (maxx - minx), (height - 30) / (maxy - miny))
    ox = (width - (maxx - minx) * scale) / 2
    oy = (height - (maxy - miny) * scale) / 2

    def pt(x, y):
        return ox + ((x - minx) if args.right else (maxx - x)) * scale, oy + (y - miny) * scale

    def circle(x, y, radius, fill, border):
        px, py = pt(x, y)
        r = radius * scale
        d.ellipse((px - r, py - r, px + r, py + r), fill=fill, outline=border, width=1)

    def box(bounds, color, edge, angle=0):
        x1, y1, x2, y2 = bounds
        x, y = (x1 + x2) / 2, (y1 + y2) / 2
        a = math.radians(angle)
        vertices = [pt(x + dx * math.cos(a) - dy * math.sin(a),
                       y + dx * math.sin(a) + dy * math.cos(a))
                    for dx, dy in ((x1 - x, y1 - y), (x2 - x, y1 - y),
                                   (x2 - x, y2 - y), (x1 - x, y2 - y))]
        d.polygon(vertices, fill=color, outline=edge, width=1)

    d.polygon([pt(*point) for point in points], fill="#b9dac8", outline="#39785a", width=3)
    right_legends = ("P", "O", "I", "U", "Y", "O-umlaut", "L", "K", "J", "H",
                     "DEL", ".", ",", "M", "N", "BSPC", "SPACE", "RET")
    for index, (legend, x, y, angle) in enumerate(KEYS):
        box((x - 7, y - 7, x + 7, y + 7), "#d8e8dc", "#92b09b", -angle)
        if not underside:
            px, py = pt(x, y - 5.2)
            d.text((px, py), right_legends[index] if args.right else legend,
                   font=small, fill="#345843", anchor="mm")

    if not underside:
        box(CONTROLLER, "#d0deef", "#55799b")
        x = (CONTROLLER[0] + CONTROLLER[2]) / 2
        y = (CONTROLLER[1] + CONTROLLER[3]) / 2
        d.text(pt(x, y), "CONTROLLER", font=small, fill="#254b70", anchor="mm")
        if not args.right:
            circle(ALPS[0], ALPS[1], ALPS[2], "#f4e7c6", "#9d7925")
            d.text(pt(ALPS[0], ALPS[1]), "ALPS", font=small, fill="#654b14", anchor="mm")
        if not args.power:
            box(RESET, "#f5b5a7", "#af4b38")
    else:
        if not args.power:
            box(POWER, "#c8dcf1", "#55799b")

    if args.routing:
        layer = (pcbnew.B_Cu if underside else pcbnew.F_Cu) if args.right else (
            pcbnew.F_Cu if underside else pcbnew.B_Cu)
        trace_color = "#9c60bd" if underside else "#c95c46"
        for track in board.GetTracks():
            if isinstance(track, pcbnew.PCB_VIA) or not track.IsOnLayer(layer):
                continue
            start, end = track.GetStart(), track.GetEnd()
            d.line((pt(mm(start.x), mm(start.y)), pt(mm(end.x), mm(end.y))),
                   fill=trace_color, width=max(2, round(scale * mm(track.GetWidth()))))
        for track in board.GetTracks():
            if isinstance(track, pcbnew.PCB_VIA):
                pos = track.GetPosition()
                circle(mm(pos.x), mm(pos.y), mm(track.GetWidth()) / 2, "#c7a86d", "#555")
                circle(mm(pos.x), mm(pos.y), mm(track.GetDrillValue()) / 2, "#f7f8f6", "#777")

    for ref, footprint in footprints.items():
        for pad in footprint.Pads():
            pos = pad.GetPosition()
            x, y = mm(pos.x), mm(pos.y)
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                circle(x, y, mm(pad.GetDrillSize().x) / 2, "#f8fafb", "#839a8d")
                continue
            layer = (pcbnew.B_Cu if underside else pcbnew.F_Cu) if args.right else (
                pcbnew.F_Cu if underside else pcbnew.B_Cu)
            if not pad.IsOnLayer(layer):
                continue
            if ref.startswith("SW"):
                color = "#4a80b2"
            elif ref == "JSEL":
                color = "#985ac4"
            elif ref.startswith("DALPS"):
                color = "#e3a73e"
            elif ref in ("SPWR", "SRESET", "JBAT"):
                color = "#e29c5c"
            else:
                color = "#bc8743"
            polygon = pad.GetEffectivePolygon()
            for n in range(polygon.OutlineCount()):
                edge = polygon.Outline(n)
                vertices = [pt(mm(edge.CPoint(i).x), mm(edge.CPoint(i).y))
                            for i in range(edge.PointCount())]
                d.polygon(vertices, fill=color, outline="#4d554b", width=1)
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                circle(x, y, mm(pad.GetDrillSize().x) / 2, "#fafbfc", "#6f7972")
        if ref.startswith("DALPS") and underside and not args.right:
            pos = footprint.GetPosition()
            x, y = mm(pos.x), mm(pos.y)
            box((x - 0.65, y - 1.4, x + 0.65, y + 1.4), "#44444a", "#25252a")
            for mark in footprint.GraphicalItems():
                if isinstance(mark, pcbnew.PCB_SHAPE) and mark.IsOnLayer(pcbnew.F_SilkS):
                    start, end = mark.GetStart(), mark.GetEnd()
                    d.line((pt(mm(start.x), mm(start.y)), pt(mm(end.x), mm(end.y))),
                           fill="#fcfcfc", width=max(2, round(scale * 0.15)))

    for x, y in holes:
        circle(x, y, 2.5, "white", "#3a4850")
    if args.power and maxx - minx > 50:
        refs = (("JBAT", "BAT"), ("SPWR", "PWR")) if underside else (("SRESET", "RESET"),)
        for ref, label in refs:
            pos = footprints[ref].GetPosition()
            d.text(pt(mm(pos.x), mm(pos.y) - 2.3), label, font=small,
                   fill="#9c3d1a", anchor="mm")
    if labels and underside:
        for index, (label, _) in enumerate(PAD_NETS, 1):
            pad = next(p for p in footprints["JSEL"].Pads() if p.GetNumber() == str(index))
            pos = pad.GetPosition()
            x, y = pt(mm(pos.x) + 2.2, mm(pos.y))
            d.text((x, y), label, font=small, fill="#4a225f", anchor="mm")
    if args.power and underside and maxx - minx < 15:
        for pad in footprints["JBAT"].Pads():
            pos = pad.GetPosition()
            x, y = mm(pos.x), mm(pos.y)
            if minx < x < maxx and miny < y < maxy:
                d.text(pt(x, y - 1.8), "+" if pad.GetNumber() == "2" else "-",
                       font=small, fill="#a03627", anchor="mm")
    image.paste(canvas, (left, top))


draw.text((35, 18), "Hawk PCB - experimental routing review" if args.routing
          else "Hawk PCB - current placement review", font=title, fill="#192b3e")
draw.text((35, 62), ("RIGHT assembly: underside shown through PCB, aligned with top." if args.right
                    else "LEFT assembly (mirrored from RHS). Underside shown through the PCB, aligned with top."),
          font=body, fill="#43586b")
draw.text((40, 100), ("RIGHT TOP (F.Cu)" if args.right else "LEFT TOP (B.Cu)") if args.routing
          else "TOP - switch bodies and controller / Alps markers", font=heading, fill="#192b3e")
draw.text((990, 100), ("RIGHT UNDERSIDE (B.Cu)" if args.right else "LEFT UNDERSIDE (F.Cu)") if args.routing
          else "UNDERSIDE - sockets, selector pads and diodes", font=heading, fill="#192b3e")
panel(30, 138, 900, 1080, (-102, 4, -72, 67))
panel(980, 138, 900, 1080, (-102, 4, -72, 67), underside=True)
draw.text((40, 1235), "UNDERSIDE DETAIL - battery (- / + / -)" if args.power else
          "UNDERSIDE DETAIL - sockets" if args.right else "UNDERSIDE DETAIL - selector wires",
          font=heading, fill="#192b3e")
draw.text((655, 1235), "UNDERSIDE DETAIL - power switch" if args.power else
          "TOP DETAIL - controller bridges" if args.right else "UNDERSIDE DETAIL - Alps / diode pads",
          font=heading, fill="#192b3e")
panel(30, 1270, 560, 340, (-73, -60, 20, 32) if args.power else (-69, -51, 6, 24),
      underside=True, labels=not args.right and not args.power)
panel(645, 1270, 560, 340, (-17, -8, 41, 53) if args.power else
      (-52, -13, 36, 58) if args.right else (-70, -47, 38, 61),
      underside=True if args.power else not args.right)
draw.text((1255, 1270), "Blue: hotswap pads", font=body, fill="#345d84")
draw.text((1255, 1305), "RHS: no Alps, diodes or selector" if args.right
          else "Purple: selector wire pads", font=body, fill="#733d95")
draw.text((1255, 1340), "Gold: header / unused holes" if args.right
          else "Gold: Alps / diode / header pads", font=body, fill="#835b16")
draw.text((1255, 1365), "No center headers on RHS" if args.right
          else "Dark: BAV70 diodes; bar = cathode", font=small, fill="#34343a")
draw.text((1255, 1385), "Orange: battery, reset, switch pads" if args.power
          else "Reset and power: markers only", font=body, fill="#344c60")
draw.text((1255, 1420), "2-pin connector: choose hole pair" if args.power
          else "Battery connector: NOT ADDED", font=heading, fill="#a03627")
draw.text((1255, 1455), "Verify + to center before soldering" if args.power
          else "Two-GND polarity selection: pending", font=body, fill="#a03627")
draw.text((1255, 1500), "Experimental traces - NOT FINISHED" if args.routing
          else "No traces. Not fabrication-ready.", font=heading, fill="#a03627")
draw.text((1255, 1535), "Body and case clearance not verified.", font=body, fill="#a03627")
draw.text((40, 1640), "Provisional: header bridges, power/reset, battery, case fit and hardware verification remain." if args.routing
          else "Provisional placement: mounting, fit, wiring, right-half operation and electrical checks remain.",
          font=body, fill="#8b382b")
output = (("hawk-power-right-review.png" if args.right else "hawk-power-left-review.png") if args.power else
          "hawk-routing-right-review.png" if args.right else
          "hawk-routing-experiment.png" if args.routing else "hawk-current-review.png")
image.save(HERE / output)
print(f"Created {output} from {board_file}")
