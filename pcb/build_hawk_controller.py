#!/usr/bin/env python3
"""Add a provisional reversible nice!nano header to the socket review."""

from pathlib import Path

import pcbnew

from build_hawk_sockets import add_pad, net, vec


HERE = Path(__file__).resolve().parent
PITCH = 2.54
X_FIRST = -18.0265
ROW_A = 39.271
ROW_B = 54.511


def header_hole(footprint, number, x, y, connection=None):
    pad = pcbnew.PAD(footprint)
    pad.SetNumber(number)
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(vec(1.7526, 1.7526))
    pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    pad.SetDrillSize(vec(1.0922, 1.0922))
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
    board = pcbnew.LoadBoard(str(HERE / "hawk-socket-review.kicad_pcb"))
    if board is None or any(fp.GetReference() == "U1" for fp in board.GetFootprints()):
        raise ValueError("Expected the socket review without a controller")

    pins = {number: net(board, f"NANO_PIN_{number:02d}_TBD")
            for number in range(1, 25)}
    footprint = pcbnew.FOOTPRINT(board)
    footprint.SetReference("U1")
    footprint.SetValue("nice!nano V2 reversible header - review only")
    footprint.Reference().SetVisible(False)
    footprint.Value().SetVisible(False)
    footprint.SetPosition(vec(0, 0))

    for column in range(12):
        x = X_FIRST - column * PITCH
        for y, inward, front_pin in ((ROW_A, 1, column + 1),
                                     (ROW_B, -1, 24 - column)):
            back_pin = 25 - front_pin
            header_hole(footprint, f"H{front_pin:02d}", x, y)
            for side, pin in (("front", front_pin), ("back", back_pin)):
                bridge_y = y - inward * 1.6 if front_pin in (10, 15) else y + inward * 1.6
                add_pad(footprint, f"{side[0].upper()}{front_pin:02d}",
                        x, bridge_y, 1.0, 1.0, side,
                        connection=pins[pin], paste=False)

    extra_x = X_FIRST - 9 * PITCH
    for number, y, name in (
        ("AUX101", ROW_A + 2.54, "ALPS_ENC_A_TBD"),
        ("AUX102", ROW_A + 5.08, "ALPS_ENC_B_TBD"),
        ("AUX107", ROW_A + 7.62, "NANO_P1_07_TBD"),
        ("AUX102R", ROW_B - 5.08, "ALPS_ENC_B_TBD"),
        ("AUX101R", ROW_B - 2.54, "ALPS_ENC_A_TBD"),
    ):
        header_hole(footprint, number, extra_x, y, net(board, name))

    board.Add(footprint)
    pcbnew.SaveBoard(str(HERE / "hawk-controller-review.kicad_pcb"), board)
    print("Created provisional controller header and side-select pads; not routed or fabrication-ready")


if __name__ == "__main__":
    main()
