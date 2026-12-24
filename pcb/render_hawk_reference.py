#!/usr/bin/env python3
"""Render the extracted lower-face reference without implying PCB completion."""

import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


PCB = Path(__file__).resolve().parent
lines = (PCB / "hawk-step-lower-outline-reference.dxf").read_text(encoding="ascii").splitlines()
data = list(zip(lines[::2], lines[1::2]))
points = []
inside = False
x = None
for code, value in data:
    if code == "0":
        inside = value == "LWPOLYLINE"
    elif inside and code == "10":
        x = float(value)
    elif inside and code == "20" and x is not None:
        points.append((x, float(value)))
        x = None
if len(points) < 3:
    raise ValueError("Missing lower-face outline")

with (PCB / "hawk-step-case-holes-reference.csv").open(newline="", encoding="ascii") as file:
    holes = [(float(row["x_mm"]), float(row["y_mm"])) for row in csv.DictReader(file)]
if len(holes) != 10:
    raise ValueError("Expected ten case holes")

image = Image.new("RGB", (1100, 1200), "#f2f5f8")
draw = ImageDraw.Draw(image)
bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
title = ImageFont.truetype(bold, 32)
text = ImageFont.truetype(regular, 21)
small = ImageFont.truetype(regular, 17)
draw.text((36, 25), "Hawk PCB - reconstructed mechanical reference", font=title, fill="#192c40")
draw.text((36, 77), "STEP lower face only | left half | top view", font=text, fill="#38536b")
draw.rounded_rectangle((36, 120, 1064, 1010), 16, fill="white", outline="#c8d5df", width=2)

min_x, max_x = min(x for x, _ in points), max(x for x, _ in points)
min_y, max_y = min(y for _, y in points), max(y for _, y in points)
scale = min(780 / (max_x - min_x), 790 / (max_y - min_y))
left = 36 + (1028 - (max_x - min_x) * scale) / 2
top = 150 + (820 - (max_y - min_y) * scale) / 2


def pixel(x, y):
    return left + (x - min_x) * scale, top + (y - min_y) * scale


polygon = [pixel(x, y) for x, y in points]
draw.polygon(polygon, fill="#b9dcc9")
draw.line(polygon + [polygon[0]], fill="#31664b", width=3)
radius = 2.5 * scale
for index, (x, y) in enumerate(holes, 1):
    px, py = pixel(x, y)
    draw.ellipse((px - radius, py - radius, px + radius, py + radius), fill="white", outline="#243f38", width=2)
    label = str(index)
    box = draw.textbbox((0, 0), label, font=small)
    draw.text((px - (box[2] - box[0]) / 2, py - (box[3] - box[1]) / 2 - 3), label, font=small, fill="#243f38")

draw.text((44, 1030), "White circles: 10 case mounting holes, 5 mm diameter", font=text, fill="#243f38")
draw.text((44, 1065), "Not yet included: power-switch extension, keys, controller, switches or traces.", font=text, fill="#9a3e26")
draw.text((44, 1100), "Outline is a sampled reference, not a fabrication-ready PCB.", font=text, fill="#9a3e26")
draw.text((44, 1150), "Approximate outline size: {:.1f} x {:.1f} mm".format(max_x - min_x, max_y - min_y), font=small, fill="#38536b")
image.save(PCB / "hawk-reconstructed-reference.png")
