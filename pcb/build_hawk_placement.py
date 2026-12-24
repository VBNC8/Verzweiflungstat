#!/usr/bin/env python3
"""Generate a mechanical placement review board; it has no electrical design."""

import csv
import math
from pathlib import Path

import pcbnew

from hawk_placement_data import ALPS, ALPS_MOUNTS, BATTERY, CONTROLLER, KEYS, POWER, RESET


HERE = Path(__file__).resolve().parent


def vec(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def outline():
    lines = (HERE / "hawk-step-lower-outline-reference.dxf").read_text(encoding="ascii").splitlines()
    points = []
    inside = False
    x = None
    for code, value in zip(lines[::2], lines[1::2]):
        if code == "0":
            inside = value == "LWPOLYLINE"
        elif inside and code == "10":
            x = float(value)
        elif inside and code == "20" and x is not None:
            points.append((x, float(value)))
            x = None
    if len(points) < 3:
        raise ValueError("No reference outline")
    start = (-8.867316, 37.75)
    end = (-13.311253, 57.197446)
    first = min(range(len(points)), key=lambda i: math.dist(points[i], start))
    last = min(range(len(points)), key=lambda i: math.dist(points[i], end))
    if first >= last or math.dist(points[first], start) > 0.03 or math.dist(points[last], end) > 0.03:
        raise ValueError("Could not locate recovered power-switch extension boundaries")
    return points[:first] + [start, (-9.0, 37.75), (-9.0, 57.197446), end] + points[last + 1:]


def line(board, start, end, layer, width=0.15):
    shape = pcbnew.PCB_SHAPE()
    shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
    shape.SetStart(vec(*start))
    shape.SetEnd(vec(*end))
    shape.SetLayer(layer)
    shape.SetWidth(pcbnew.FromMM(width))
    board.Add(shape)


def circle(board, center, radius, layer, width=0.15):
    shape = pcbnew.PCB_SHAPE()
    shape.SetShape(pcbnew.SHAPE_T_CIRCLE)
    shape.SetCenter(vec(*center))
    shape.SetEnd(vec(center[0] + radius, center[1]))
    shape.SetLayer(layer)
    shape.SetWidth(pcbnew.FromMM(width))
    board.Add(shape)


def text(board, label, position, size=1.0):
    item = pcbnew.PCB_TEXT(board)
    item.SetText(label)
    item.SetPosition(vec(*position))
    item.SetTextSize(vec(size, size))
    item.SetTextThickness(pcbnew.FromMM(0.15))
    item.SetLayer(pcbnew.Dwgs_User)
    board.Add(item)


def rectangle(board, bounds, angle=0):
    x1, y1, x2, y2 = bounds
    x, y = (x1 + x2) / 2, (y1 + y2) / 2
    a = math.radians(angle)
    corners = []
    for dx, dy in ((x1 - x, y1 - y), (x2 - x, y1 - y),
                   (x2 - x, y2 - y), (x1 - x, y2 - y)):
        corners.append((x + dx * math.cos(a) - dy * math.sin(a),
                        y + dx * math.sin(a) + dy * math.cos(a)))
    for start, end in zip(corners, corners[1:] + corners[:1]):
        line(board, start, end, pcbnew.Dwgs_User)


def main():
    board = pcbnew.BOARD()
    points = outline()
    for start, end in zip(points, points[1:] + points[:1]):
        line(board, start, end, pcbnew.Edge_Cuts, 0.05)

    with (HERE / "hawk-step-case-holes-reference.csv").open(newline="", encoding="ascii") as f:
        holes = list(csv.DictReader(f))
    if len(holes) != 10:
        raise ValueError("Expected ten 5 mm mounting holes")
    for hole in holes:
        circle(board, (float(hole["x_mm"]), float(hole["y_mm"])), 2.5, pcbnew.Edge_Cuts, 0.05)

    for number, (legend, x, y, angle) in enumerate(KEYS, 1):
        rectangle(board, (x - 7, y - 7, x + 7, y + 7), -angle)
        circle(board, (x, y), 2.15, pcbnew.Dwgs_User)
        text(board, f"{number} {legend}", (x, y - 4.5), 0.8)
    rectangle(board, CONTROLLER)
    text(board, "CONTROLLER TOP", (-32, 46.89))
    rectangle(board, RESET)
    text(board, "RESET TOP", (-74, 62), 0.8)
    rectangle(board, POWER)
    text(board, "PWR BOTTOM", (-12, 52), 0.7)
    circle(board, ALPS[:2], ALPS[2], pcbnew.Dwgs_User)
    text(board, "ALPS LEFT ONLY", ALPS[:2], 0.8)
    for center in ALPS_MOUNTS:
        circle(board, center, 1.15, pcbnew.Dwgs_User)
    circle(board, BATTERY, 1.0, pcbnew.Dwgs_User)
    text(board, "BAT BOTTOM", (BATTERY[0], BATTERY[1] + 3), 0.8)
    text(board, "SEL AREA (TBC)", (-39, 51), 0.6)
    text(board, "PLACEMENT ONLY - NO FOOTPRINTS OR ROUTING", (-48, 73), 1.0)
    pcbnew.SaveBoard(str(HERE / "hawk-placement-review.kicad_pcb"), board)
    print("Created placement review: markers only, no electrical footprints or routing")


if __name__ == "__main__":
    main()
