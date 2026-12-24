#!/usr/bin/env python3
"""Visualize socket review geometry; other component bodies are estimates."""

import csv
import math
from pathlib import Path

import pcbnew
from PIL import Image, ImageDraw, ImageFont

from build_hawk_placement import outline
from hawk_placement_data import ALPS, ALPS_MOUNTS, BATTERY, CONTROLLER, KEYS, POWER, RESET


HERE = Path(__file__).resolve().parent
board = pcbnew.LoadBoard(str(HERE / "hawk-socket-review.kicad_pcb"))
footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
image = Image.new("RGB", (1800, 1400), "#f2f5f8")
d = ImageDraw.Draw(image)
bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
title = ImageFont.truetype(bold, 30)
heading = ImageFont.truetype(bold, 22)
label = ImageFont.truetype(regular, 14)
text = ImageFont.truetype(regular, 20)
d.text((40, 20), "Hawk PCB - provisional reversible socket geometry", font=title, fill="#192b3e")
d.text((40, 65), "Left assembly shown; both views use the same orientation.", font=text, fill="#43586b")
points = outline()
with (HERE / "hawk-step-case-holes-reference.csv").open(newline="", encoding="ascii") as f:
    holes = [(float(row["x_mm"]), float(row["y_mm"])) for row in csv.DictReader(f)]


def panel(left, title_text, underside=False):
    top, width, height = 115, 840, 1080
    d.rounded_rectangle((left, top, left + width, top + height), radius=12,
                        fill="white", outline="#cbd7e0", width=2)
    d.text((left + 20, top + 16), title_text, font=heading, fill="#192b3e")
    minx, maxx, miny, maxy = -102, 4, -72, 67
    scale = min((width - 70) / (maxx - minx), (height - 110) / (maxy - miny))
    origin_x = left + (width - (maxx - minx) * scale) / 2
    origin_y = top + 70 + (height - 100 - (maxy - miny) * scale) / 2

    def point(x, y):
        return origin_x + (x - minx) * scale, origin_y + (y - miny) * scale

    def circle(x, y, radius, fill, border):
        px, py = point(x, y)
        r = radius * scale
        d.ellipse((px - r, py - r, px + r, py + r), fill=fill, outline=border, width=1)

    def rectangle(bounds, fill, border, angle=0):
        x1, y1, x2, y2 = bounds
        x, y = (x1 + x2) / 2, (y1 + y2) / 2
        a = math.radians(angle)
        corners = []
        for dx, dy in ((x1 - x, y1 - y), (x2 - x, y1 - y),
                       (x2 - x, y2 - y), (x1 - x, y2 - y)):
            corners.append(point(x + dx * math.cos(a) - dy * math.sin(a),
                                 y + dx * math.sin(a) + dy * math.cos(a)))
        d.polygon(corners, fill=fill, outline=border, width=1)

    def centered(x, y, value, color="#263b4d"):
        px, py = point(x, y)
        box = d.textbbox((0, 0), value, font=label)
        d.text((px - (box[2] - box[0]) / 2, py - 8), value, font=label, fill=color)

    d.polygon([point(*p) for p in points], fill="#b9dac8", outline="#39785a", width=3)
    for index, (legend, x, y, angle) in enumerate(KEYS, 1):
        rectangle((x - 7, y - 7, x + 7, y + 7), "#deebe2", "#80a290", -angle)
        for pad in footprints[f"SW{index}"].Pads():
            px, py = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                circle(px, py, pcbnew.ToMM(pad.GetDrillSize().x) / 2, "#f7f9fa", "#91a89b")
            elif underside and pad.IsOnLayer(pcbnew.B_Cu):
                polygon = pad.GetEffectivePolygon()
                if polygon.OutlineCount() != 1:
                    raise ValueError(f"Unexpected copper polygon for SW{index}")
                edge = polygon.Outline(0)
                vertices = [point(pcbnew.ToMM(edge.CPoint(i).x), pcbnew.ToMM(edge.CPoint(i).y))
                            for i in range(edge.PointCount())]
                d.polygon(vertices, fill="#477cae", outline="#1c405b")
        if not underside:
            centered(x, y - 5.2, legend, "#274b39")
    for x, y in holes:
        circle(x, y, 2.5, "white", "#303e47")
    rectangle(CONTROLLER, "#bcd2ea", "#416b90")
    centered(-32, 46.89, "CONTROLLER")
    rectangle(RESET, "#f4a18c", "#a73f2b")
    rectangle(POWER, "#83b5e5", "#1a5b97")
    circle(*ALPS, "#f3dfae", "#ac8324")
    centered(ALPS[0], ALPS[1], "ALPS")
    for x, y in ALPS_MOUNTS:
        circle(x, y, 1.15, "white", "#865f15")
    circle(BATTERY[0], BATTERY[1], 0.75, "#f7c66b", "#845c16")
    circle(-39, 51, 0.75, "#b38be0", "#6a389b")


panel(35, "Top: switch and body markers")
panel(925, "Underside: hotswap solder pads", underside=True)
d.text((45, 1220), "Blue pads: provisional hotswap copper on the underside; opposite-face pads are not shown.", font=text, fill="#26394f")
d.text((45, 1260), "Controller, reset, power, Alps and connector areas remain approximate markers only.", font=text, fill="#26394f")
d.text((45, 1300), "No controller wiring, other component footprints or routing. Do not fabricate.", font=text, fill="#9a3e26")
d.text((45, 1340), "Right-half fit, socket fit, polarity and physical clearance still require verification.", font=text, fill="#9a3e26")
image.save(HERE / "hawk-socket-review.png")
