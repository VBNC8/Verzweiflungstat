#!/usr/bin/env python3
"""Check the provisional controller grid and side-select net mapping."""

import re
import unittest
from pathlib import Path

import pcbnew

from build_hawk_controller import PIN_NETS, PITCH, ROW_A, ROW_B, X_FIRST


HERE = Path(__file__).resolve().parent


class ControllerReviewTest(unittest.TestCase):
    def test_firmware_uses_matching_gpio_for_mirrored_keys(self):
        gpio_lists = []
        for side in ("left", "right"):
            overlay = (HERE.parent / f"config/boards/shields/hawk/hawk_{side}.overlay").read_text(
                encoding="utf-8"
            )
            inputs = overlay.split("input-gpios", 1)[1].split(";", 1)[0]
            gpios = re.findall(
                r"<&gpio([01])\s+(\d+)\s+\(GPIO_ACTIVE_LOW\s*\|\s*GPIO_PULL_UP\)>",
                inputs,
            )
            self.assertEqual(len(re.findall(r"<\s*&gpio[01]\b[^>]*>", inputs)), 18, side)
            self.assertEqual(len(gpios), 18, side)
            self.assertEqual(len(set(gpios)), 18, side)
            gpio_lists.append(gpios)

        left, right = gpio_lists
        physical_to_right = (4, 3, 2, 1, 0, 9, 8, 7, 6, 5,
                             14, 13, 12, 11, 10, 17, 16, 15)
        for index, mirrored in enumerate(physical_to_right):
            with self.subTest(switch=index + 1):
                self.assertEqual(left[index], right[mirrored])
        self.assertNotIn(("1", "1"), left)
        self.assertNotIn(("1", "2"), left)

    def test_peripheral_transform_offsets_right_inputs(self):
        shield = HERE.parent / "config/boards/shields/hawk"
        common = (shield / "hawk.dtsi").read_text(encoding="utf-8")
        for side in ("left", "right"):
            overlay = (shield / f"hawk_{side}.overlay").read_text(encoding="utf-8")
            self.assertIn('#include "hawk.dtsi"', overlay)
        self.assertIn("zmk,matrix-transform = &default_transform;", common)
        positions = [int(value) for value in re.findall(r"RC\(0,\s*(\d+)\)", common)]
        self.assertEqual(positions, list(range(36)))
        right = (shield / "hawk_right.overlay").read_text(encoding="utf-8")
        self.assertRegex(right, r"&default_transform\s*\{\s*col-offset\s*=\s*<18>\s*;")

    def test_header_and_mirrored_select_pads(self):
        board = pcbnew.LoadBoard(str(HERE / "hawk-controller-review.kicad_pcb"))
        controller = next(fp for fp in board.GetFootprints() if fp.GetReference() == "U1")
        pads = {pad.GetNumber(): pad for pad in controller.Pads()}
        self.assertEqual(len(pads), 75)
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
                        bridge_y = y - inward * 1.6 if pin == 15 else y + inward * 1.6
                        self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().y), bridge_y, places=4)
                        self.assertEqual(pad.GetNetname(), PIN_NETS[selected])
                        self.assertFalse(pad.IsOnLayer(pcbnew.F_Paste))
                        self.assertFalse(pad.IsOnLayer(pcbnew.B_Paste))
        for label, y, net in (("AUX101", ROW_B - 2.54, "ALPS_ENC_A_TBD"),
                              ("AUX102", ROW_B - 5.08, "ALPS_ENC_B_TBD"),
                              ("AUX107", ROW_A + 7.62, "NANO_P1_07_TBD")):
            pad = pads[label]
            self.assertEqual(pad.GetNetname(), net)
            self.assertEqual(pad.GetAttribute(), pcbnew.PAD_ATTRIB_PTH)
            self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().x), X_FIRST - 9 * PITCH, places=4)
            self.assertAlmostEqual(pcbnew.ToMM(pad.GetPosition().y), y, places=4)
        self.assertEqual(len(list(board.GetTracks())), 0)

    def test_outward_facing_controller_power_selection(self):
        board = pcbnew.LoadBoard(str(HERE / "hawk-power-ground-review.kicad_pcb"))
        controller = next(fp for fp in board.GetFootprints() if fp.GetReference() == "U1")
        pads = {pad.GetNumber(): pad for pad in controller.Pads()}
        # USB end: P0.06 and RAW in row 1, three GND pins in rows 2-4.
        for prefix, expected in (
            ("F", {1: "SW05_SIGNAL_TBD", 2: "SW04_SIGNAL_TBD",
                   3: "GND", 4: "GND", 21: "NANO_VCC_TBD",
                   22: "NANO_RST_TBD", 23: "GND", 24: "NANO_RAW_TBD"}),
            ("B", {1: "NANO_RAW_TBD", 2: "GND", 3: "NANO_RST_TBD",
                   4: "NANO_VCC_TBD", 21: "GND", 22: "GND",
                   23: "SW04_SIGNAL_TBD", 24: "SW05_SIGNAL_TBD"}),
        ):
            for number, net in expected.items():
                with self.subTest(side=prefix, hole=number):
                    self.assertEqual(pads[f"{prefix}{number:02d}"].GetNetname(), net)

    def test_header_pin_assignments_match_left_key_gpios(self):
        overlay = (HERE.parent / "config/boards/shields/hawk/hawk_left.overlay").read_text(
            encoding="utf-8"
        )
        inputs = overlay.split("input-gpios", 1)[1].split(";", 1)[0]
        gpios = re.findall(
            r"<&gpio([01])\s+(\d+)\s+\(GPIO_ACTIVE_LOW\s*\|\s*GPIO_PULL_UP\)>",
            inputs,
        )
        # Pin order from the nice!nano physical header / ZMK Pro Micro map.
        header_gpio = {
            1: ("0", "6"), 2: ("0", "8"), 5: ("0", "17"),
            6: ("0", "20"), 7: ("0", "22"), 8: ("0", "24"),
            9: ("1", "0"), 10: ("0", "11"), 11: ("1", "4"),
            12: ("1", "6"), 13: ("0", "9"), 14: ("0", "10"),
            15: ("1", "11"), 16: ("1", "13"), 17: ("1", "15"),
            18: ("0", "2"), 19: ("0", "29"), 20: ("0", "31"),
        }
        for header, gpio in header_gpio.items():
            with self.subTest(header=header):
                self.assertEqual(PIN_NETS[header], f"SW{gpios.index(gpio) + 1:02d}_SIGNAL_TBD")


if __name__ == "__main__":
    unittest.main()
