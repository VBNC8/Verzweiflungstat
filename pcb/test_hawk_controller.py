#!/usr/bin/env python3
"""Check the provisional controller grid and side-select net mapping."""

import unittest
from pathlib import Path

import pcbnew

from build_hawk_controller import PITCH, ROW_A, ROW_B, X_FIRST


HERE = Path(__file__).resolve().parent


class ControllerReviewTest(unittest.TestCase):
    def test_header_and_mirrored_select_pads(self):
        board = pcbnew.LoadBoard(str(HERE / "hawk-controller-review.kicad_pcb"))
        controller = next(fp for fp in board.GetFootprints() if fp.GetReference() == "U1")
        pads = {pad.GetNumber(): pad for pad in controller.Pads()}
        self.assertEqual(len(pads), 72)
        for column in range(12):
            x = X_FIRST - column * PITCH
            for y, inward, pin in ((ROW_A, 1, column + 1),
                                   (ROW_B, -1, 24 - column)):
                with self.subTest(pin=pin):
                    hole = pads[f"H{pin:02d}"]
                    self.assertEqual(hole.GetAttribute(), pcbnew.PAD_ATTRIB_PTH)
                    self.assertAlmostEqual(pcbnew.ToMM(hole.GetDrillSize().x), 1.0922)
                    self.assertAlmostEqual(pcbnew.ToMM(hole.GetPosition().x), x, places=4)
                    self.assertAlmostEqual(pcbnew.ToMM(hole.GetPosition().y), y, places=4)
                    self.assertEqual(hole.GetNetname(), "")
                    for prefix, layer, selected in (("F", pcbnew.F_Cu, pin),
                                                     ("B", pcbnew.B_Cu, 25 - pin)):
                        pad = pads[f"{prefix}{pin:02d}"]
                        self.assertTrue(pad.IsOnLayer(layer))
                        self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().x), x, places=4)
                        self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().y), y + inward * 1.6, places=4)
                        self.assertEqual(pad.GetNetname(), f"NANO_PIN_{selected:02d}_TBD")
                        self.assertFalse(pad.IsOnLayer(pcbnew.F_Paste))
                        self.assertFalse(pad.IsOnLayer(pcbnew.B_Paste))
        self.assertEqual(len(list(board.GetTracks())), 0)


if __name__ == "__main__":
    unittest.main()
