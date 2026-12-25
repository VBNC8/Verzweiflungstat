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

    def test_selected_socket_pattern_on_latest_board(self):
        board = pcbnew.LoadBoard(str(HERE / "hawk-power-ground-review.kicad_pcb"))
        footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
        # Published Kailh MX socket lands and holes, in the front-side
        # orientation. The opposite socket is reflected and rotated 180 degrees.
        lands = {
            (pcbnew.F_Cu, "1"): (7.085, -2.54),
            (pcbnew.F_Cu, "2"): (-5.842, -5.08),
            (pcbnew.B_Cu, "1"): (-5.842, 5.08),
            (pcbnew.B_Cu, "2"): (7.085, 2.54),
        }
        holes = {(-2.54, -5.08), (3.81, -2.54), (-2.54, 5.08), (3.81, 2.54)}
        for index, (_, x, y, angle) in enumerate(KEYS, 1):
            fp = footprints[f"SW{index}"]
            radians = math.radians(angle)

            def local(position):
                dx = pcbnew.ToMM(position.x) - x
                dy = pcbnew.ToMM(position.y) - y
                return (round(dx * math.cos(radians) - dy * math.sin(radians), 3),
                        round(-dx * math.sin(radians) - dy * math.cos(radians), 3))

            with self.subTest(switch=index):
                actual_holes = {
                    local(p.GetPosition()) for p in fp.Pads()
                    if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                    and abs(pcbnew.ToMM(p.GetDrillSize().x) - 3.05) < 0.001
                }
                self.assertEqual(actual_holes, holes)
                for pad in fp.Pads():
                    if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                        layer = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
                        self.assertEqual(local(pad.GetPosition()), lands[(layer, pad.GetNumber())])


if __name__ == "__main__":
    unittest.main()
