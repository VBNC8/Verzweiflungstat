#!/usr/bin/env python3
"""Export an unrouted review with temporary autorouter keepouts."""

import argparse
import csv
import math
from pathlib import Path

import pcbnew

from build_hawk_sockets import vec


HERE = Path(__file__).resolve().parent


def keepout(board, points, layer):
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetIsRuleArea(True)
    zone.SetDoNotAllowTracks(True)
    zone.SetDoNotAllowVias(True)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowFootprints(False)
    zone.SetDoNotAllowCopperPour(False)
    polygon = zone.Outline()
    polygon.NewOutline()
    for point in points:
        polygon.Append(vec(*point))
    board.Add(zone)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--board", type=Path, default=HERE / "hawk-selector-review.kicad_pcb")
    args = parser.parse_args()
    if not args.output_dir.is_dir():
        raise ValueError(f"Output directory does not exist: {args.output_dir}")
    board = pcbnew.LoadBoard(str(args.board))
    controller = next(fp for fp in board.GetFootprints() if fp.GetReference() == "U1")
    pads = {pad.GetNumber(): pad for pad in controller.Pads()}
    for number in range(1, 25):
        hole = pads[f"H{number:02d}"].GetPosition()
        bridge = pads[f"F{number:02d}"].GetPosition()
        x = pcbnew.ToMM(hole.x)
        midpoint = pcbnew.ToMM((hole.y + bridge.y) // 2)
        points = ((x - 0.7, midpoint - 0.08), (x + 0.7, midpoint - 0.08),
                  (x + 0.7, midpoint + 0.08), (x - 0.7, midpoint + 0.08))
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            keepout(board, points, layer)

    with (HERE / "hawk-step-case-holes-reference.csv").open(newline="", encoding="ascii") as source:
        for row in csv.DictReader(source):
            x, y = float(row["x_mm"]), float(row["y_mm"])
            radius = float(row["diameter_mm"]) / 2 + 0.35
            points = [(x + radius * math.cos(2 * math.pi * i / 48),
                       y + radius * math.sin(2 * math.pi * i / 48)) for i in range(48)]
            for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                keepout(board, points, layer)

    board_path = args.output_dir / "hawk-routing-input.kicad_pcb"
    dsn_path = args.output_dir / "hawk-routing-input.dsn"
    pcbnew.SaveBoard(str(board_path), board)
    if not pcbnew.ExportSpecctraDSN(board, str(dsn_path)):
        raise RuntimeError("Could not export routing input")
    print(f"Exported experimental routing input to {dsn_path}")


if __name__ == "__main__":
    main()
