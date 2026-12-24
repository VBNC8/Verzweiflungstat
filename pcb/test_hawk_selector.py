#!/usr/bin/env python3
"""Check selector pad functions against the hardware combos."""

import re
import unittest
from pathlib import Path

import pcbnew


HERE = Path(__file__).resolve().parent


class SelectorReviewTest(unittest.TestCase):
    def test_wire_pads_and_combos(self):
        board = pcbnew.LoadBoard(str(HERE / "hawk-selector-review.kicad_pcb"))
        fp = next(f for f in board.GetFootprints() if f.GetReference() == "JSEL")
        pads = {p.GetNumber(): p for p in fp.Pads()}
        expected = ("GND", "SW12_SIGNAL_TBD", "SW10_SIGNAL_TBD",
                    "SW07_SIGNAL_TBD", "SW06_SIGNAL_TBD", "SW08_SIGNAL_TBD")
        self.assertEqual(len(pads), 6)
        for index, net in enumerate(expected, 1):
            pad = pads[str(index)]
            self.assertEqual(pad.GetNetname(), net)
            self.assertTrue(pad.IsOnLayer(pcbnew.B_Cu))
            self.assertFalse(pad.IsOnLayer(pcbnew.F_Cu))
            self.assertFalse(pad.IsOnLayer(pcbnew.B_Paste))
        labels = {item.GetText() for item in fp.GraphicalItems()
                  if isinstance(item, pcbnew.FP_TEXT) and item.IsOnLayer(pcbnew.B_SilkS)
                  and item.IsMirrored()}
        self.assertEqual(labels, {"GND", "X", "G", "S", "A", "D"})

        keymap = (HERE.parent / "config/hawk.keymap").read_text(encoding="utf-8")
        for action, partner in (("bt0", 9), ("bt1", 6), ("bt2", 5), ("usb", 7)):
            match = re.search(rf"combo_{action}\s*\{{[^}}]*key-positions\s*=\s*<([^>]+)>", keymap)
            self.assertIsNotNone(match, action)
            self.assertEqual(set(map(int, match.group(1).split())), {11, partner})
        self.assertEqual(len(list(board.GetTracks())), 0)


if __name__ == "__main__":
    unittest.main()
