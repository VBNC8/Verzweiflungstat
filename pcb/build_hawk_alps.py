#!/usr/bin/env python3
"""Draft the left-only Alps and its underside combo-diode network."""

from pathlib import Path

import pcbnew

from build_hawk_sockets import add_pad, net, vec
from hawk_placement_data import ALPS


HERE = Path(__file__).resolve().parent

# Reference numbering and dimensions from the independent breakout documented
# in README.md; direction and angular orientation remain provisional.
CONTACTS = {
    1: (-1.5, 7.8, "ALPS_UP_TBD"),
    2: (1.0, 6.98, "ALPS_CENTER"),
    3: (6.86, 3.75, "GND"),
    4: (7.8, 1.5, "ALPS_LEFT_TBD"),
    5: (7.8, -1.5, "ALPS_ENC_B_TBD"),
    6: (1.5, -7.8, "ALPS_DOWN_TBD"),
    7: (-1.0, -5.78, "GND"),
    8: (-1.5, -7.8, "GND"),
    9: (-7.8, -1.5, "ALPS_RIGHT_TBD"),
    10: (-7.8, 1.5, "ALPS_ENC_A_TBD"),
}

LOCATING_HOLE = (-3.8, 1.5, 1.2)

# Each BAV70 has two anodes (1, 2) and a common cathode (3). The
# pull-up key inputs feed the switch contact through the diodes.
DIODE_PAIRS = (
    ("ALPS_UP_TBD", "SW12_SIGNAL_TBD", None),
    ("ALPS_DOWN_TBD", "SW11_SIGNAL_TBD", None),
    ("ALPS_LEFT_TBD", "SW13_SIGNAL_TBD", None),
    ("ALPS_RIGHT_TBD", "SW14_SIGNAL_TBD", None),
    ("ALPS_CENTER", "SW01_SIGNAL_TBD", "SW15_SIGNAL_TBD"),
)


def plated_hole(footprint, number, x, y, connection):
    pad = pcbnew.PAD(footprint)
    pad.SetNumber(str(number))
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(vec(1.5, 1.5))
    pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    pad.SetDrillSize(vec(1, 1))
    layers = pcbnew.LSET.AllCuMask()
    layers.AddLayer(pcbnew.F_Mask)
    layers.AddLayer(pcbnew.B_Mask)
    pad.SetLayerSet(layers)
    pad.SetPosition(vec(x, y))
    pad.SetLocalCoord()
    if connection is not None:
        pad.SetNet(connection)
    footprint.Add(pad)


def main():
    board = pcbnew.LoadBoard(str(HERE / "hawk-controller-review.kicad_pcb"))
    if board is None or any(fp.GetReference() == "JALPS" for fp in board.GetFootprints()):
        raise ValueError("Expected the controller review without Alps components")

    nets = {item.GetNetname(): item for item in board.GetNetsByName().values()}
    for name in ("ALPS_UP_TBD", "ALPS_DOWN_TBD", "ALPS_LEFT_TBD", "ALPS_RIGHT_TBD",
                 "ALPS_CENTER"):
        nets[name] = net(board, name)
    x, y, _ = ALPS
    switch = pcbnew.FOOTPRINT(board)
    switch.SetReference("JALPS")
    switch.SetValue("RKJXT1F42001 - orientation TBD")
    switch.SetLayer(pcbnew.B_Cu)
    switch.Reference().SetVisible(False)
    switch.Value().SetVisible(False)
    switch.SetPosition(vec(x, y))
    for number, (dx, dy, connection) in CONTACTS.items():
        plated_hole(switch, number, x - dx, y + dy,
                    nets[connection] if connection else None)
    dx, dy, diameter = LOCATING_HOLE
    add_pad(switch, "", -dx, dy, diameter, diameter, "front", drill=diameter)
    board.Add(switch)

    for index, (contact, first, second) in enumerate(DIODE_PAIRS, 1):
        footprint = pcbnew.FOOTPRINT(board)
        footprint.SetReference(f"DALPS{index}")
        footprint.SetValue("BAV70 - underside, left only")
        footprint.Reference().SetVisible(False)
        footprint.Value().SetVisible(False)
        # A compact review grid, not a verified component placement.
        px = x - 5 + ((index - 1) % 3) * 4
        py = y - 4 + ((index - 1) // 3) * 4
        if index == 2:
            px -= 0.4
            py += 0.1
        elif index == 3:
            px += 0.3
            py += 0.5
        footprint.SetPosition(vec(px, py))
        footprint.SetLayer(pcbnew.F_Cu)
        for number, dx, dy, connection in ((1, -1, -0.95, first),
                                            (2, -1, 0.95, second),
                                            (3, 1, 0, contact)):
            if connection is None:
                pad = pcbnew.PAD(footprint)
                pad.SetNumber(str(number))
                pad.SetShape(pcbnew.PAD_SHAPE_RECT)
                pad.SetSize(vec(0.9, 0.8))
                pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
                layers = pcbnew.LSET()
                for layer in (pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste):
                    layers.AddLayer(layer)
                pad.SetLayerSet(layers)
                pad.SetPosition(vec(px + dx, py + dy))
                pad.SetLocalCoord()
                footprint.Add(pad)
            else:
                add_pad(footprint, number, dx, dy, 0.9, 0.8, "front",
                        connection=nets[connection])
        cathode_mark = pcbnew.FP_SHAPE(footprint)
        cathode_mark.SetShape(pcbnew.SHAPE_T_SEGMENT)
        cathode_mark.SetStart(vec(px + 1.8, py - 0.55))
        cathode_mark.SetEnd(vec(px + 1.8, py + 0.55))
        cathode_mark.SetLocalCoord()
        cathode_mark.SetWidth(pcbnew.FromMM(0.15))
        cathode_mark.SetLayer(pcbnew.F_SilkS)
        footprint.Add(cathode_mark)
        for offset in ((1.6,) if index == 2 else (-1.6, 1.6)):
            body_mark = pcbnew.FP_SHAPE(footprint)
            body_mark.SetShape(pcbnew.SHAPE_T_SEGMENT)
            body_mark.SetStart(vec(px - 0.7, py + offset))
            body_mark.SetEnd(vec(px + 0.7, py + offset))
            body_mark.SetLocalCoord()
            body_mark.SetWidth(pcbnew.FromMM(0.12))
            body_mark.SetLayer(pcbnew.F_SilkS)
            footprint.Add(body_mark)
        board.Add(footprint)

    pcbnew.SaveBoard(str(HERE / "hawk-alps-review.kicad_pcb"), board)
    print("Created provisional left-only Alps and underside combo diodes; unrouted")


if __name__ == "__main__":
    main()
