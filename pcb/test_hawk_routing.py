#!/usr/bin/env python3
"""Check experimental routing, including both controller bridge choices."""

import re
import tempfile
import unittest
from pathlib import Path

import pcbnew

from import_hawk_routing import parse


HERE = Path(__file__).resolve().parent


class RoutingReviewTest(unittest.TestCase):
    def test_session_parser_rejects_incomplete_input(self):
        self.assertEqual(parse('(session "name" (routes))')[0], "session")
        for text in ("(session", "(session))", "(session)(session)"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse(text)

    def test_both_controller_selections_have_no_kicad_electrical_errors(self):
        for side, layer in (("F", pcbnew.F_Cu), ("B", pcbnew.B_Cu)):
            with self.subTest(side=side), tempfile.TemporaryDirectory() as directory:
                board = pcbnew.LoadBoard(str(HERE / "hawk-routing-experiment.kicad_pcb"))
                controller = next(fp for fp in board.GetFootprints() if fp.GetReference() == "U1")
                pads = {pad.GetNumber(): pad for pad in controller.Pads()}
                for number in range(1, 25):
                    hole = pads[f"H{number:02d}"]
                    bridge = pads[f"{side}{number:02d}"]
                    self.assertEqual(hole.GetNetname(), "")
                    hole.SetNet(bridge.GetNet())
                    track = pcbnew.PCB_TRACK(board)
                    track.SetStart(hole.GetPosition())
                    track.SetEnd(bridge.GetPosition())
                    track.SetLayer(layer)
                    track.SetWidth(pcbnew.FromMM(0.3))
                    track.SetNet(bridge.GetNet())
                    board.Add(track)
                board.SetFileName(str(Path(directory) / "bridged.kicad_pcb"))
                report = Path(directory) / "drc.txt"
                pcbnew.WriteDRCReport(board, str(report), pcbnew.EDA_UNITS_MILLIMETRES, True)
                violations = re.findall(r"^\[([^]]+)\]", report.read_text(), re.MULTILINE)
                self.assertEqual(set(violations), {"lib_footprint_issues"})


if __name__ == "__main__":
    unittest.main()
