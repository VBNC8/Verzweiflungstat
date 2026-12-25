#!/usr/bin/env python3
"""Add provisional reversible battery, power and reset footprints."""

from pathlib import Path

import pcbnew

from build_hawk_controller import header_hole
from build_hawk_sockets import add_pad, net, vec
from hawk_placement_data import BATTERY


HERE = Path(__file__).resolve().parent


def footprint(board, reference, value, x, y):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(reference)
    fp.SetValue(value)
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetPosition(vec(x, y))
    return fp


def plated_hole(fp, number, x, y, connection):
    pad = pcbnew.PAD(fp)
    pad.SetNumber(str(number))
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(vec(1.7, 1.7))
    pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    pad.SetDrillSize(vec(0.9, 0.9))
    layers = pcbnew.LSET.AllCuMask()
    layers.AddLayer(pcbnew.F_Mask)
    layers.AddLayer(pcbnew.B_Mask)
    pad.SetLayerSet(layers)
    pad.SetPosition(vec(x, y))
    pad.SetLocalCoord()
    pad.SetNet(connection)
    fp.Add(pad)


def main():
    board = pcbnew.LoadBoard(str(HERE / "hawk-selector-review.kicad_pcb"))
    nets = {item.GetNetname(): item for item in board.GetNetsByName().values()}
    nets["BAT_POS"] = net(board, "BAT_POS")

    x, y = BATTERY[0] + 2.5, BATTERY[1]
    fp = footprint(board, "JBAT", "2-pin JST PH on 3-hole polarity footprint", x, y)
    for number, dx, name in ((1, -2, "GND"), (2, 0, "BAT_POS"), (3, 2, "GND")):
        plated_hole(fp, number, x + dx, y, nets[name])
    for layer, mirrored in ((pcbnew.F_SilkS, False), (pcbnew.B_SilkS, True)):
        for dx, label in ((-2, "-"), (0, "+"), (2, "-")):
            text = pcbnew.FP_TEXT(fp)
            text.SetText(label)
            text.SetTextSize(vec(1.0, 1.0))
            text.SetTextThickness(pcbnew.FromMM(0.12))
            text.SetLayer(layer)
            text.SetMirrored(mirrored)
            text.SetPosition(vec(x + dx, y - 1.8))
            text.SetLocalCoord()
            fp.Add(text)
    board.Add(fp)

    x, y = -12.0, 46.9
    fp = footprint(board, "SPWR", "PCM12SMTR reversible; 300 mA max", x, y)
    for side, sign in (("front", 1), ("back", -1)):
        for number, dy, connection in ((1, 2.25, None), (2, -0.75, "BAT_POS"),
                                        (3, -2.25, "NANO_RAW_TBD")):
            if connection:
                add_pad(fp, number, -1.735, sign * dy, 1.5, 0.7, side,
                        connection=nets[connection])
            else:
                pad = pcbnew.PAD(fp)
                pad.SetNumber(str(number))
                pad.SetShape(pcbnew.PAD_SHAPE_RECT)
                pad.SetSize(vec(1.5, 0.7))
                pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
                layers = pcbnew.LSET()
                for layer in ((pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste)
                              if side == "front" else
                              (pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_Paste)):
                    layers.AddLayer(layer)
                pad.SetLayerSet(layers)
                pad.SetPosition(vec(x - 1.735, y + sign * dy))
                pad.SetLocalCoord()
                fp.Add(pad)
        for dx in (-1.085, 1.125):
            for dy in (-3.65, 3.65):
                pad = pcbnew.PAD(fp)
                pad.SetShape(pcbnew.PAD_SHAPE_RECT)
                pad.SetSize(vec(0.8, 1.0))
                pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
                layers = pcbnew.LSET()
                for layer in ((pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste)
                              if side == "front" else
                              (pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_Paste)):
                    layers.AddLayer(layer)
                pad.SetLayerSet(layers)
                pad.SetPosition(vec(x + dx, y + dy))
                pad.SetLocalCoord()
                fp.Add(pad)
    for dy in (-1.5, 1.5):
        add_pad(fp, "", 0.025, dy, 0.9, 0.9, "front", drill=0.9)
    board.Add(fp)

    x, y = -74, 59
    fp = footprint(board, "SRESET", "MJTP1243 reset (2 pin)", x, y)
    for number, dx, name in ((1, -3.25, "GND"), (2, 3.25, "NANO_RST_TBD")):
        header_hole(fp, str(number), x + dx, y, nets[name])
    board.Add(fp)
    pcbnew.SaveBoard(str(HERE / "hawk-power-review.kicad_pcb"), board)
    print("Created provisional unrouted reversible power and reset review")


if __name__ == "__main__":
    main()
