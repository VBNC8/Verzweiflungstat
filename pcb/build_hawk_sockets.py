#!/usr/bin/env python3
"""Add recovered reversible switch footprints to the placement-only board."""

import math
from pathlib import Path

import pcbnew

from hawk_placement_data import KEYS


HERE = Path(__file__).resolve().parent


def vec(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def net(board, name):
    item = pcbnew.NETINFO_ITEM(board, name)
    board.Add(item)
    return item


def offset(x, y, angle):
    angle = math.radians(angle)
    return x * math.cos(angle) - y * math.sin(angle), -(x * math.sin(angle) + y * math.cos(angle))


def add_pad(footprint, number, x, y, width, height, layer, *, angle=0, drill=None, connection=None,
            paste=True):
    pad = pcbnew.PAD(footprint)
    pad.SetNumber(str(number))
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE if drill else pcbnew.PAD_SHAPE_RECT)
    pad.SetSize(vec(width, height))
    if drill:
        pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        pad.SetDrillSize(vec(drill, drill))
        pad.SetLayerSet(pcbnew.LSET.AllCuMask())
    else:
        pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        layers = pcbnew.LSET()
        for item in ((pcbnew.F_Cu, pcbnew.F_Mask) if layer == "front"
                     else (pcbnew.B_Cu, pcbnew.B_Mask)):
            layers.AddLayer(item)
        if paste:
            layers.AddLayer(pcbnew.F_Paste if layer == "front" else pcbnew.B_Paste)
        pad.SetLayerSet(layers)
        pad.SetNet(connection)
    origin = footprint.GetPosition()
    delta = vec(x, y)
    pad.SetPosition(pcbnew.VECTOR2I(origin.x + delta.x, origin.y + delta.y))
    pad.SetLocalCoord()
    pad.SetOrientationDegrees(angle)
    footprint.Add(pad)


def main():
    board = pcbnew.LoadBoard(str(HERE / "hawk-placement-review.kicad_pcb"))
    if board is None or list(board.GetFootprints()):
        raise ValueError("Expected the placement-only board with no footprints")
    ground = net(board, "GND")

    for index, (legend, x, y, angle) in enumerate(KEYS, 1):
        signal = net(board, f"SW{index:02d}_SIGNAL_TBD")
        footprint = pcbnew.FOOTPRINT(board)
        footprint.SetReference(f"SW{index}")
        footprint.SetValue(f"Reversible MX socket {legend} - review only")
        footprint.Reference().SetVisible(False)
        footprint.Value().SetVisible(False)
        footprint.SetPosition(vec(x, y))

        for number, local_x, local_y, layer in (
            (1, 7.085, -2.54, "front"),
            (2, -5.842, -5.08, "front"),
            (2, 7.085, 2.54, "back"),
            (1, -5.842, 5.08, "back"),
        ):
            dx, dy = offset(local_x, local_y, angle)
            add_pad(footprint, number, dx, dy, 2.55, 2.5, layer,
                    angle=angle, connection=signal if number == 1 else ground)

        for local_x, local_y in ((-2.54, -5.08), (3.81, -2.54),
                                 (-2.54, 5.08), (3.81, 2.54)):
            dx, dy = offset(local_x, local_y, angle)
            add_pad(footprint, "", dx, dy, 3.05, 3.05, "front", drill=3.05)
        for local_x in (-5.08, 5.08):
            dx, dy = offset(local_x, 0, angle)
            add_pad(footprint, "", dx, dy, 1.8, 1.8, "front", drill=1.8)
        add_pad(footprint, "", 0, 0, 4.3, 4.3, "front", drill=4.3)
        board.Add(footprint)

    pcbnew.SaveBoard(str(HERE / "hawk-socket-review.kicad_pcb"), board)
    print("Created 18 provisional reversible socket footprints; unrouted, not for fabrication")


if __name__ == "__main__":
    main()
