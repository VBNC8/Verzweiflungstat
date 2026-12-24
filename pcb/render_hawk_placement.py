#!/usr/bin/env python3
"""Render approximate left and mirrored right mechanical placement markers."""

import csv
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from build_hawk_placement import outline
from hawk_placement_data import ALPS, ALPS_MOUNTS, BATTERY, CONTROLLER, KEYS, POWER, RESET


HERE = Path(__file__).resolve().parent
image = Image.new("RGB", (1800, 1440), "#f2f5f8")
d = ImageDraw.Draw(image)
bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
title = ImageFont.truetype(bold, 32)
heading = ImageFont.truetype(bold, 24)
label = ImageFont.truetype(regular, 14)
text = ImageFont.truetype(regular, 21)
d.text((40, 20), "Hawk PCB - reconstructed placement markers", font=title, fill="#192b3e")
d.text((40, 68), "Mechanical review only: no verified footprints, socket pads, diodes or routing.", font=text, fill="#9a3e26")
points = outline()
with (HERE / "hawk-step-case-holes-reference.csv").open(newline="", encoding="ascii") as f:
    holes = [(float(row["x_mm"]), float(row["y_mm"])) for row in csv.DictReader(f)]


def panel(left, title_text, mirrored=False):
    top, width, height = 120, 840, 1110
    d.rounded_rectangle((left, top, left + width, top + height), radius=12,
                        fill="white", outline="#cbd7e0", width=2)
    d.text((left + 20, top + 16), title_text, font=heading, fill="#192b3e")
    minx, maxx, miny, maxy = -102, 4, -72, 67
    scale = min((width - 70) / (maxx - minx), (height - 110) / (maxy - miny))
    origin_x = left + (width - (maxx - minx) * scale) / 2
    origin_y = top + 70 + (height - 100 - (maxy - miny) * scale) / 2

    def point(x, y):
        x = minx + maxx - x if mirrored else x
        return origin_x + (x - minx) * scale, origin_y + (y - miny) * scale

    def circle(x, y, radius, fill, border):
        px, py = point(x, y)
        r = radius * scale
        d.ellipse((px - r, py - r, px + r, py + r), fill=fill, outline=border, width=2)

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
    for number, (legend, x, y, angle) in enumerate(KEYS, 1):
        rectangle((x - 7, y - 7, x + 7, y + 7), "#deebe2", "#80a290", -angle)
        circle(x, y, 2.15, "#f7f9fa", "#91a89b")
        centered(x, y - 4.7, str(number) if mirrored else legend, "#274b39")
    for x, y in holes:
        circle(x, y, 2.5, "white", "#303e47")
    rectangle(CONTROLLER, "#bcd2ea", "#416b90")
    centered(-32, 46.89, "CONTROLLER")
    rectangle(RESET, "#f4a18c", "#a73f2b")
    rectangle(POWER, "#83b5e5", "#1a5b97")
    circle(*ALPS, "#e7ead2" if mirrored else "#f3dfae", "#ac8324")
    centered(ALPS[0], ALPS[1], "UNPOPULATED" if mirrored else "ALPS")
    for x, y in ALPS_MOUNTS:
        circle(x, y, 1.15, "white", "#865f15")
    circle(BATTERY[0], BATTERY[1], 0.75, "#f7c66b", "#845c16")
    circle(-39, 51, 0.75, "#b38be0", "#6a389b")


panel(35, "Left - assembled top", mirrored=False)
panel(925, "Right - mirrored top (concept)", mirrored=True)
d.text((45, 1255), "White circles: case holes   |   Red: reset, top   |   Blue: power, underside", font=text, fill="#26394f")
d.text((45, 1295), "Gold: battery area, underside   |   Purple: approximate selector area, underside", font=text, fill="#26394f")
d.text((45, 1335), "Key squares are body markers only; socket rotations and underside parts are NOT reconstructed.", font=text, fill="#9a3e26")
d.text((45, 1375), "Mirroring and fit are not yet verified. Not suitable for fabrication.", font=text, fill="#9a3e26")
image.save(HERE / "hawk-placement-review.png")
