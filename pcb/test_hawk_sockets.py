#!/usr/bin/env python3
"""Functional checks for the provisional reversible socket geometry."""

import math
import unittest
from pathlib import Path

import pcbnew

from hawk_placement_data import KEYS


HERE = Path(__file__).resolve().parent


class SocketReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = pcbnew.LoadBoard(str(HERE / "hawk-socket-review.kicad_pcb"))
        cls.footprints = {fp.GetReference(): fp for fp in cls.board.GetFootprints()}

    def test_positions_and_reversible_copper(self):
        self.assertEqual(len(self.footprints), 18)
        for index, (_, x, y, angle) in enumerate(KEYS, 1):
            with self.subTest(switch=index):
                fp = self.footprints[f"SW{index}"]
                self.assertAlmostEqual(pcbnew.ToMM(fp.GetPosition().x), x, places=4)
                self.assertAlmostEqual(pcbnew.ToMM(fp.GetPosition().y), y, places=4)
                smd = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
                self.assertEqual(len(smd), 4)
                expected = {
                    ("1", pcbnew.F_Cu): (7.085, -2.54),
                    ("2", pcbnew.F_Cu): (-5.842, -5.08),
                    ("2", pcbnew.B_Cu): (7.085, 2.54),
                    ("1", pcbnew.B_Cu): (-5.842, 5.08),
                }
                radians = math.radians(angle)
                for pad in smd:
                    layers = [layer for layer in (pcbnew.F_Cu, pcbnew.B_Cu) if pad.IsOnLayer(layer)]
                    self.assertEqual(len(layers), 1)
                    key = (pad.GetNumber(), layers[0])
                    local_x, local_y = expected.pop(key)
                    dx = local_x * math.cos(radians) - local_y * math.sin(radians)
                    dy = -(local_x * math.sin(radians) + local_y * math.cos(radians))
                    self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().x), x + dx, places=4)
                    self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().y), y + dy, places=4)
                    expected_net = f"SW{index:02d}_SIGNAL_TBD" if pad.GetNumber() == "1" else "GND"
                    self.assertEqual(pad.GetNetname(), expected_net)
                self.assertFalse(expected)

    def test_drills_and_board_outline(self):
        for fp in self.footprints.values():
            holes = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
            diameters = sorted(round(pcbnew.ToMM(p.GetDrillSize().x), 2) for p in holes)
            self.assertEqual(diameters, [1.8, 1.8, 3.05, 3.05, 3.05, 3.05, 4.3])
        outline = pcbnew.SHAPE_POLY_SET()
        self.assertTrue(self.board.GetBoardPolygonOutlines(outline))
        self.assertEqual(outline.OutlineCount(), 1)
        self.assertEqual(outline.HoleCount(0), 10)
        self.assertEqual(len(list(self.board.GetTracks())), 0)


if __name__ == "__main__":
    unittest.main()
