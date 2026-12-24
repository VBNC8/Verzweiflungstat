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
        switch = {int(p.GetNumber()): p for p in footprints["JALPS"].Pads()}
        for number, (_, _, name) in CONTACTS.items():
            self.assertEqual(switch[number].GetNetname(), name or "")
        self.assertEqual(switch[5].GetNetname(), "ALPS_ENC_B_TBD")
        self.assertEqual(switch[10].GetNetname(), "ALPS_ENC_A_TBD")
        self.assertEqual(switch[7].GetNetname(), "GND")
        self.assertEqual(switch[8].GetNetname(), "GND")

        connections = {}
        self.assertEqual(len([ref for ref in footprints if ref.startswith("DALPS")]), 5)
        for index in range(1, 6):
            fp = footprints[f"DALPS{index}"]
            pads = {int(p.GetNumber()): p for p in fp.Pads()}
            for pad in pads.values():
                self.assertTrue(pad.IsOnLayer(pcbnew.B_Cu))
                self.assertFalse(pad.IsOnLayer(pcbnew.F_Cu))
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
