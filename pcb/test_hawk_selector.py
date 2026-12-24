#!/usr/bin/env python3
"""Check selector pad functions against the hardware combos."""

import math
import re
import unittest
from pathlib import Path

import pcbnew

from build_hawk_placement import outline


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
            self.assertTrue(pad.IsOnLayer(pcbnew.F_Cu))
            self.assertFalse(pad.IsOnLayer(pcbnew.B_Cu))
            self.assertFalse(pad.IsOnLayer(pcbnew.F_Paste))
            self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().x), -60.4, places=4)
            self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().y), 8.65 + (index - 1) * 2.54, places=4)
            x, y = (pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y))
            polygon = outline()
            edges = list(zip(polygon, polygon[1:] + polygon[:1]))
            inside = False
            for (ax, ay), (bx, by) in edges:
                if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
                    inside = not inside
                dx, dy = bx - ax, by - ay
                length_squared = dx * dx + dy * dy
                t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / length_squared)) if length_squared else 0
                self.assertGreaterEqual(math.hypot(x - ax - t * dx, y - ay - t * dy), 1.5)
            self.assertTrue(inside)
        labels = {item.GetText() for item in fp.GraphicalItems()
                  if isinstance(item, pcbnew.FP_TEXT) and item.IsOnLayer(pcbnew.F_SilkS)
                  and not item.IsMirrored()}
        self.assertEqual(labels, {"GND", "X", "G", "S", "A", "D"})

        keymap = (HERE.parent / "config/hawk.keymap").read_text(encoding="utf-8")
        for action, partner in (("bt0", 9), ("bt1", 6), ("bt2", 5), ("usb", 7)):
            match = re.search(rf"combo_{action}\s*\{{[^}}]*key-positions\s*=\s*<([^>]+)>", keymap)
            self.assertIsNotNone(match, action)
            self.assertEqual(set(map(int, match.group(1).split())), {11, partner})
        self.assertEqual(len(list(board.GetTracks())), 0)


if __name__ == "__main__":
    unittest.main()
