#!/usr/bin/env python3
"""Check experimental routing, including both controller bridge choices."""

import re
import tempfile
import unittest
from pathlib import Path

import pcbnew

from build_hawk_controller import PIN_NETS
from import_hawk_routing import parse


HERE = Path(__file__).resolve().parent


class RoutingReviewTest(unittest.TestCase):
    def test_session_parser_rejects_incomplete_input(self):
        self.assertEqual(parse('(session "name" (routes))')[0], "session")
        for text in ("(session", "(session))", "(session)(session)"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse(text)

    def test_right_socket_nets_and_controller_match_firmware(self):
        board = pcbnew.LoadBoard(str(HERE / "hawk-routing-experiment.kicad_pcb"))
        footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
        controller = {pad.GetNumber(): pad for pad in footprints["U1"].Pads()}
        overlay = (HERE.parent / "config/boards/shields/hawk/hawk_right.overlay").read_text(
            encoding="utf-8"
        )
        inputs = overlay.split("input-gpios", 1)[1].split(";", 1)[0]
        gpios = re.findall(
            r"<&gpio([01])\s+(\d+)\s+\(GPIO_ACTIVE_LOW\s*\|\s*GPIO_PULL_UP\)>", inputs
        )
        self.assertEqual(len(gpios), 18)
        header_gpio = {
            1: ("0", "6"), 2: ("0", "8"), 5: ("0", "17"),
            6: ("0", "20"), 7: ("0", "22"), 8: ("0", "24"),
            9: ("1", "0"), 10: ("0", "11"), 11: ("1", "4"),
            12: ("1", "6"), 13: ("0", "9"), 14: ("0", "10"),
            15: ("1", "11"), 16: ("1", "13"), 17: ("1", "15"),
            18: ("0", "2"), 19: ("0", "29"), 20: ("0", "31"),
        }
        physical_to_right = (4, 3, 2, 1, 0, 9, 8, 7, 6, 5,
                             14, 13, 12, 11, 10, 17, 16, 15)
        for index, right_index in enumerate(physical_to_right, 1):
            with self.subTest(switch=index):
                net = f"SW{index:02d}_SIGNAL_TBD"
                pads = {p.GetNumber(): p for p in footprints[f"SW{index}"].Pads()
                        if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.IsOnLayer(pcbnew.B_Cu)}
                self.assertEqual(pads["1"].GetNetname(), net)
                self.assertEqual(pads["2"].GetNetname(), "GND")
                pin, = (number for number, name in PIN_NETS.items() if name == net)
                self.assertEqual(header_gpio[pin], gpios[right_index])
                self.assertEqual(controller[f"F{pin:02d}"].GetNetname(), net)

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
