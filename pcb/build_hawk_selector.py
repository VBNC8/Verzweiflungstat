#!/usr/bin/env python3
"""Add left-side wire pads for the separate BT/USB selector."""

from pathlib import Path

import pcbnew

from build_hawk_sockets import add_pad, vec


HERE = Path(__file__).resolve().parent
PAD_NETS = (
    ("GND", "GND"),
    ("X", "SW12_SIGNAL_TBD"),
    ("G", "SW10_SIGNAL_TBD"),
    ("S", "SW07_SIGNAL_TBD"),
    ("A", "SW06_SIGNAL_TBD"),
    ("D", "SW08_SIGNAL_TBD"),
)
PAD_X = -35.4
FIRST_Y = 19.2 - 2.5 * 2.54


def main():
    board = pcbnew.LoadBoard(str(HERE / "hawk-alps-review.kicad_pcb"))
    if board is None or any(fp.GetReference() == "JSEL" for fp in board.GetFootprints()):
        raise ValueError("Expected the Alps review without selector pads")
    nets = {item.GetNetname(): item for item in board.GetNetsByName().values()}
    footprint = pcbnew.FOOTPRINT(board)
    footprint.SetReference("JSEL")
    footprint.SetValue("Selector wires - underside, left only")
    footprint.Reference().SetVisible(False)
    footprint.Value().SetVisible(False)
    footprint.SetPosition(vec(PAD_X, FIRST_Y))
    footprint.SetLayer(pcbnew.B_Cu)
    for index, (label, net_name) in enumerate(PAD_NETS):
        dy = index * 2.54
        add_pad(footprint, index + 1, 0, dy, 2, 2, "back",
                connection=nets[net_name], paste=False)
        pad = next(p for p in footprint.Pads() if p.GetNumber() == str(index + 1))
        pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        text = pcbnew.FP_TEXT(footprint)
        text.SetText(label)
        text.SetTextSize(vec(0.8, 0.8))
        text.SetTextThickness(pcbnew.FromMM(0.12))
        text.SetLayer(pcbnew.B_SilkS)
        text.SetMirrored(True)
        text.SetPosition(vec(PAD_X + 2.6, FIRST_Y + dy))
        text.SetLocalCoord()
        footprint.Add(text)
    board.Add(footprint)
    pcbnew.SaveBoard(str(HERE / "hawk-selector-review.kicad_pcb"), board)
    print("Created provisional underside selector wire pads; unrouted")


if __name__ == "__main__":
    main()
