#!/usr/bin/env python3
"""Add filled, isolated-island-free GND zones to the power-routing review."""

from pathlib import Path

import pcbnew

from build_hawk_controller import JUMPER_MASK_MARGIN_MM


HERE = Path(__file__).resolve().parent


def main():
    board = pcbnew.LoadBoard(str(HERE / "hawk-power-routing.kicad_pcb"))
    if board is None or list(board.Zones()):
        raise ValueError("Expected the routed power review without copper zones")
    ground = board.FindNet("GND")
    if ground is None:
        raise ValueError("Board has no GND net")
    controller = next(fp for fp in board.GetFootprints() if fp.GetReference() == "U1")
    pads = {pad.GetNumber(): pad for pad in controller.Pads()}
    for number in range(1, 25):
        for prefix in ("H", "F", "B"):
            pads[f"{prefix}{number:02d}"].SetLocalSolderMaskMargin(
                pcbnew.FromMM(JUMPER_MASK_MARGIN_MM)
            )
    outline = pcbnew.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(outline) or outline.OutlineCount() != 1:
        raise ValueError("Expected one valid board outline")

    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(ground)
        zone.SetOutline(outline)
        zone.SetLocalClearance(pcbnew.FromMM(0.3))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        zone.SetThermalReliefGap(pcbnew.FromMM(0.3))
        zone.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.3))
        zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        board.Add(zone)

    if not pcbnew.ZONE_FILLER(board).Fill(board.Zones()):
        raise RuntimeError("KiCad could not fill the ground zones")
    output = HERE / "hawk-power-ground-review.kicad_pcb"
    pcbnew.SaveBoard(str(output), board)
    print(f"Saved filled GND zones on both layers to {output}")


if __name__ == "__main__":
    main()
