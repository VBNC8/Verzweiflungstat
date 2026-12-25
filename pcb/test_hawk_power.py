#!/usr/bin/env python3
"""Verify the reversible power review and its controller connections."""

import itertools
import re
import tempfile
import unittest
from pathlib import Path

import pcbnew


HERE = Path(__file__).resolve().parent


class PowerReviewTest(unittest.TestCase):
    def test_battery_reset_and_both_switch_faces(self):
        board = pcbnew.LoadBoard(str(HERE / "hawk-power-routing.kicad_pcb"))
        fp = {item.GetReference(): item for item in board.GetFootprints()}
        battery = {p.GetNumber(): p for p in fp["JBAT"].Pads()}
        self.assertEqual([battery[str(n)].GetNetname() for n in (1, 2, 3)],
                         ["GND", "BAT_POS", "GND"])
        xs = [pcbnew.ToMM(battery[str(n)].GetPosition().x) for n in (1, 2, 3)]
        self.assertAlmostEqual(xs[1] - xs[0], 2)
        self.assertAlmostEqual(xs[2] - xs[1], 2)
        reset = {p.GetNumber(): p.GetNetname() for p in fp["SRESET"].Pads()}
        self.assertEqual(reset, {"1": "GND", "2": "NANO_RST_TBD"})
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            switch = {p.GetNumber(): p.GetNetname() for p in fp["SPWR"].Pads()
                      if p.GetNumber() and p.IsOnLayer(layer)}
            self.assertEqual(switch, {"1": "", "2": "BAT_POS", "3": "NANO_RAW_TBD"})

    def test_ground_planes_are_filled_and_remove_islands(self):
        board = pcbnew.LoadBoard(str(HERE / "hawk-power-ground-review.kicad_pcb"))
        zones = {z.GetLayer(): z for z in board.Zones()}
        self.assertEqual(set(zones), {pcbnew.F_Cu, pcbnew.B_Cu})
        for layer, zone in zones.items():
            with self.subTest(layer=layer):
                self.assertEqual(zone.GetNetname(), "GND")
                self.assertTrue(zone.IsFilled())
                self.assertTrue(zone.HasFilledPolysForLayer(layer))
                self.assertGreater(zone.GetFilledArea() / 1e12, 100)
                self.assertEqual(zone.GetIslandRemovalMode(), pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
                self.assertEqual(zone.Outline().HoleCount(0), 10)

    def test_both_controller_selections_have_no_electrical_errors(self):
        boards = ("hawk-power-routing.kicad_pcb", "hawk-power-ground-review.kicad_pcb")
        for filename, (side, layer) in itertools.product(boards, (("F", pcbnew.F_Cu), ("B", pcbnew.B_Cu))):
            with self.subTest(board=filename, side=side), tempfile.TemporaryDirectory() as directory:
                board = pcbnew.LoadBoard(str(HERE / filename))
                controller = next(fp for fp in board.GetFootprints() if fp.GetReference() == "U1")
                pads = {p.GetNumber(): p for p in controller.Pads()}
                for number in range(1, 25):
                    hole, bridge = pads[f"H{number:02d}"], pads[f"{side}{number:02d}"]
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
                if list(board.Zones()):
                    self.assertTrue(pcbnew.ZONE_FILLER(board).Fill(board.Zones()))
                report = Path(directory) / "drc.txt"
                pcbnew.WriteDRCReport(board, str(report), pcbnew.EDA_UNITS_MILLIMETRES, True)
                violations = re.findall(r"^\[([^]]+)\]", report.read_text(), re.MULTILINE)
                self.assertEqual(set(violations), {"lib_footprint_issues"})


if __name__ == "__main__":
    unittest.main()
