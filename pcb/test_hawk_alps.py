#!/usr/bin/env python3
"""Verify the Alps draft against the hardware combos in the keymap."""

import re
import unittest
from pathlib import Path

import pcbnew

from build_hawk_alps import CONTACTS


HERE = Path(__file__).resolve().parent


class AlpsReviewTest(unittest.TestCase):
    def test_combo_diodes_and_encoder(self):
        board = pcbnew.LoadBoard(str(HERE / "hawk-alps-review.kicad_pcb"))
        footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
        self.assertEqual(footprints["JALPS"].GetLayer(), pcbnew.B_Cu)
        switch_pads = list(footprints["JALPS"].Pads())
        switch = {int(p.GetNumber()): p for p in switch_pads if p.GetNumber()}
        center = footprints["JALPS"].GetPosition()
        for number, (dx, dy, name) in CONTACTS.items():
            pad = switch[number]
            self.assertEqual(pad.GetNetname(), name or "")
            self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().x - center.x), -dx, places=4)
            self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().y - center.y), dy, places=4)
        # Mounting-side drawing: the contact is opposite the lever direction.
        for number, dx, dy, name in ((1, -1.5, 7.8, "ALPS_UP_TBD"),
                                     (4, 7.8, 1.5, "ALPS_LEFT_TBD"),
                                     (6, 1.5, -7.8, "ALPS_DOWN_TBD"),
                                     (9, -7.8, -1.5, "ALPS_RIGHT_TBD")):
            pad = switch[number]
            self.assertEqual(pad.GetNetname(), name)
            self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().x - center.x), -dx, places=4)
            self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().y - center.y), dy, places=4)
        self.assertEqual(switch[5].GetNetname(), "ALPS_ENC_B_TBD")
        self.assertEqual(switch[10].GetNetname(), "ALPS_ENC_A_TBD")
        self.assertEqual(switch[7].GetNetname(), "GND")
        self.assertEqual(switch[8].GetNetname(), "GND")
        holes = [p for p in switch_pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
        self.assertEqual(len(holes), 1)
        hole = holes[0]
        origin = footprints["JALPS"].GetPosition()
        self.assertAlmostEqual(pcbnew.ToMM(hole.GetPosition().x - origin.x), 3.8, places=4)
        self.assertAlmostEqual(pcbnew.ToMM(hole.GetPosition().y - origin.y), 1.5, places=4)
        self.assertAlmostEqual(pcbnew.ToMM(hole.GetDrillSize().x), 1.2)
        self.assertEqual(hole.GetNetname(), "")

        connections = {}
        self.assertEqual(len([ref for ref in footprints if ref.startswith("DALPS")]), 5)
        for index in range(1, 6):
            fp = footprints[f"DALPS{index}"]
            pads = {int(p.GetNumber()): p for p in fp.Pads()}
            for pad in pads.values():
                self.assertTrue(pad.IsOnLayer(pcbnew.F_Cu))
                self.assertFalse(pad.IsOnLayer(pcbnew.B_Cu))
            marks = [item for item in fp.GraphicalItems()
                     if isinstance(item, pcbnew.PCB_SHAPE) and item.IsOnLayer(pcbnew.F_SilkS)]
            self.assertEqual(len(marks), 2 if index == 2 else 3)
            cathode_pad = pads[3].GetPosition()
            mark, = (item for item in marks if item.GetStart().x == item.GetEnd().x)
            self.assertGreater(mark.GetStart().x, cathode_pad.x)
            self.assertEqual(mark.GetStart().x, mark.GetEnd().x)
            self.assertLess(mark.GetStart().y, cathode_pad.y)
            self.assertGreater(mark.GetEnd().y, cathode_pad.y)
            cathode = pads[3].GetNetname()
            for number in (1, 2):
                anode = pads[number].GetNetname()
                if anode:
                    connections.setdefault(cathode, []).append(int(anode[2:4]) - 1)

        # A directional actuation closes PUSH-COM and PUSH to its direction.
        center = connections["ALPS_CENTER"]
        self.assertEqual(sorted(center), [0, 14])
        self.assertEqual(sum(map(len, connections.values())), 6)
        self.assertEqual(set(connections),
                         {"ALPS_CENTER", "ALPS_UP_TBD", "ALPS_DOWN_TBD",
                          "ALPS_LEFT_TBD", "ALPS_RIGHT_TBD"})
        keymap = (HERE.parent / "config/hawk.keymap").read_text(encoding="utf-8")
        for action, net in (("up", "ALPS_UP_TBD"), ("down", "ALPS_DOWN_TBD"),
                            ("prev", "ALPS_LEFT_TBD"), ("next", "ALPS_RIGHT_TBD"),
                            ("pp", "ALPS_CENTER")):
            match = re.search(rf"combo_{action}\s*\{{[^}}]*key-positions\s*=\s*<([^>]+)>", keymap)
            self.assertIsNotNone(match, action)
            expected = sorted(map(int, match.group(1).split()))
            actual = center if net == "ALPS_CENTER" else center + connections[net]
            self.assertEqual(sorted(actual), expected, action)
            layer_one = re.search(
                rf"combo_{action}_l1\s*\{{[^}}]*key-positions\s*=\s*<([^>]+)>", keymap
            )
            self.assertIsNotNone(layer_one, action)
            self.assertEqual(sorted(actual), sorted(map(int, layer_one.group(1).split())), action)
        self.assertEqual(len(list(board.GetTracks())), 0)


if __name__ == "__main__":
    unittest.main()
