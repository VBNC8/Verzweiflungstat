# Hawk PCB reconstruction

These are mechanical references for rebuilding the left Hawk PCB, not a
finished PCB or fabrication files. The original editable board and routing
session were not recovered.

## Handoff: 25 December 2026

The recovery branch is `copilot/hawk-pcb-reconstruction`. Open
[`hawk-power-ground-review.kicad_pcb`](hawk-power-ground-review.kicad_pcb)
for the latest routed, filled review; earlier boards and PNGs are historical
reviews, not necessarily representations of its latest jumper mask openings.
**Do not manufacture this design yet.**

Agreed design: one reversible bare board for both halves, with F.Cu-up as the
right top and B.Cu-up as the left top. The nice!nano V2 components face away
from the keyboard PCB on both sides. Populate the Alps, its diodes, the
separate selector connections and the three center controller headers on the
left only. Bridge only the populated controller face. The selected MX socket
is Kailh CPG151101S11. Each half uses a protected 3.7 V LiPo in the 100-500 mAh
range; leave the nice!nano boost charging jumper open. The JST-PH receptacle
has two pins and is fitted into either adjacent pair of the three PCB holes
marked `- / + / -`. Exact battery and connector polarity must be verified.
Firmware changes are permitted to suit the PCB.

To resume:

1. Establish and review a complete source schematic and both assembly net
   mappings, including power, controller face selection, Alps and selector.
   The netless plated controller holes make bare-board DRC insufficient.
2. Resolve the 0.2 mm battery/RAW routes and validate trace, via, switch,
   connector and cell ratings for actual operating and charging conditions.
   A blanket widening to 0.25 mm produced clearance violations. Confirm the
   selected cell's charge limits, protection, polarity and physical fit.
3. Check both assemblies against actual parts and case, including socket
   bodies, 4.3 mm switch center holes, controller/center-pad orientation,
   jumper solderability, switch and reset access, and battery clearance.
4. Refill copper and run electrical and manufacturing checks after edits.
   The last bare-board KiCad 7 report had 48 intentional controller
   `solder_mask_bridge` errors and 29 generated-footprint library warnings;
   investigate all findings and do not suppress mask checks globally.
5. Build and verify both firmware halves and their key/selector/Alps behavior.
   ZMK tracks `main`; the latest GitHub Actions runs ended `action_required`
   without a verified build. Inspect GitHub Actions for the required action.

The last full PCB test run passed 18 tests; it does not establish hardware
fit, battery safety or fabrication readiness. The regeneration commands and
more detailed limitations are below.

## Review artifacts

- `hawk-current-state-recovered.png` is the last recovered placement preview.
  It shows the later thumb-socket rotation, reset position and power switch.
- `hawk-step-lower-outline-reference.dxf` approximates the STEP lower-face
  outline using sampled line segments. It includes the ten 5 mm mounting holes
  but not the power-switch extension.
- `hawk-step-case-holes-reference.csv` records those hole positions in the
  reference's X/-Z coordinate system, in millimeters.
- `hawk-reconstructed-reference.png` visualizes the extracted outline and holes.
- `hawk-placement-review.kicad_pcb` is a preliminary mechanical review board.
  It adds the recovered USB-side extension and body markers for the keys,
  controller, Alps, reset, power and battery. These are drawings, not real
  component footprints; the selector label is only an approximate area.
- `hawk-placement-review.png` shows these markers as a left-side view and a
  conceptual mirrored right-side view. This does not verify reversible fit.
- `hawk-socket-review.kicad_pcb` adds 18 provisional reversible MX hotswap
  footprints, with front and back copper lands and switch/socket drill holes.
  Their switch-signal nets are placeholders and no connections are routed.
  `hawk-socket-review.png` shows the top and the left assembly's underside.
- `hawk-controller-review.kicad_pcb` adds a provisional 2x12 nice!nano V2
  header at the recovered location. Each plated header hole has a separate
  adjacent solder-bridge pad on each face, following the reversible approach
  illustrated by the user's Hector36 reference. Only the pad on the populated
  controller face would be bridged to the hole. Opposite-face pad pairs have
  mirrored key-signal and provisional power/reset nets; no bridge is
  preconnected or routed. Three
  additional GPIO holes are for the left-side Alps assembly only. The H15
  bridge pads are moved outside the header row to clear those holes; their
  solderability is not yet verified.
- `hawk-alps-review.kicad_pcb` adds a provisional left-only RKJXT1F42001
  footprint and five BAV70 dual-diode packages on the underside (six diodes
  used). The underside silkscreen line beside each package marks its common
  cathode (pad 3), and short lines indicate the package ends; BAV70 packages do not necessarily have a diode-style band,
  so align the single-pin side with that line. These have assigned logical nets
  but **no tracks**. Neither the Alps nor its diodes are populated on the right
  half. The switch's locating pin has a separate 1.2 mm non-plated hole.
- `hawk-selector-review.kicad_pcb` adds six labeled underside solder pads
  for wires to the separate left-side Bluetooth/USB selector board. Their
  provisional placement is in a vertical row between the keys and thumb cluster;
  they are not routed.
- `hawk-current-review.png` shows the latest board in top and underside
  placement views for the left assembly. The underside is shown through the
  board, in the same orientation as the top view.
- The routing previews now show the reversible MX/hotswap solder pads on both
  PCB faces. Only the face populated on a given assembly should be used.
- `hawk-routing-experiment.kicad_pcb` and `hawk-routing-experiment.png` show
  an **incomplete, non-fabrication routing experiment** on that placement.
  The existing key, selector, diode, encoder and ground nets have tracks;
  the controller's 24 header holes are intentionally netless and still need
  solder bridges. Reset, power and battery footprints and their wiring are
  missing. This experiment is a layout review, not a finished electrical
  design.
- `hawk-routing-right-review.png` shows the same routed board as a right
  assembly. It is not a second board or an additional set of traces.
- `hawk-power-review.kicad_pcb` and `hawk-power-routing.kicad_pcb` add
  provisional reversible battery, power and reset footprints; the latter
  reroutes the existing nets as well. `hawk-power-left-review.png` and
  `hawk-power-right-review.png` show this newer experiment. These are review
  artifacts, not production files.
- `hawk-power-ground-review.kicad_pcb` is the latest review board: it adds
  filled GND copper zones on F.Cu and B.Cu to the power-routing experiment.
  Existing GND tracks remain; disconnected copper islands are removed. It
  also has the widened controller jumper mask openings described below;
  the earlier routed review boards do not.

The same bare board must support both halves: switches, controller and reset on
the assembled top; sockets, power, diodes, battery and selector connections on
the assembled underside. The Alps is populated on the left only. The key
markers do not specify socket orientation or pad locations.

For the current review, the previously displayed F.Cu-up outline is treated as
the right assembly, as identified by the user. The left assembly is the
flipped board: its top is B.Cu, and its underside is F.Cu. The Alps contact
and locating-hole pattern is reflected for that face; the controller's three
additional GPIO holes are positioned for the left-side controller orientation.
The diode and selector pads are on F.Cu only and are populated or connected
only on the left; the right has no Alps, selector, diodes, or center headers.
The physical switch orientation and controller mounting still require
confirmation against the actual parts and case.

The previous session's final socket rotations were S: 99 degrees, X: 279
degrees, ESC: 339 degrees, and TAB: 231.8 degrees in its layout convention.
These are used in the socket review. The previous session also recorded the
user's approval for the reverse-face switch to rotate 180 degrees, changing two
socket-hole positions from the supplied STEP model. Check case clearance for
both configurations.

The user selected nice!nano V2 as the controller reference. The header pin
numbers and extra-pad assignments are provisional. On both halves the
controller's components must face **away** from the keyboard PCB. With USB
toward the end of the header at X = -18.0265 mm, the right assembly uses the
F.Cu bridge pads and the left assembly uses B.Cu bridge pads. Verify that
the actual controller's RAW and GND pins match the selected pads before
applying power. Only the left-side
assembly uses the additional GPIO holes; no mirrored extra holes are provided.
Reversible electrical connectivity and routability have not been verified. Confirm
that the selected sockets, the controller and the solder bridges are physically
accessible and fit together on both faces. Bridging both faces or using a
wrong pin mapping could damage the controller or battery.

For the proposed common-net reversible wiring, the right firmware GPIO list
now mirrors each left key row and thumb row. This assumes the right assembly
uses the corresponding mirrored physical switches; verify the mapping on the
assembled board. The prior right GPIO assignments did not match the proposed
left switch nets, so the changed overlay must not be used on hardware wired
for those prior assignments. Controller bridge-pad nets are assigned to the
18 switch signals and provisional power/reset nets. They are routed in the
newer power and ground review boards, but physical pin numbering and mounting orientation need
verification before use. Pin assignment was cross-checked against the
[ZMK Pro Micro GPIO aliases](https://github.com/zmkfirmware/zmk/blob/v0.2.0/app/boards/arm/nice_nano/arduino_pro_micro_pins.dtsi)
and the [nice!nano header layout](https://github.com/ceoloide/ergogen-footprints/blob/main/mcu_nice_nano.js).

The Alps diode network follows the `Hawk-wireless` keymap: up = Q+X+B,
down = Q+Z+B, left/previous = Q+C+B, right/next = Q+V+B and
center = Q+B. Layer 1 uses the same key combinations with the keymap's
layer-specific actions. Following the user's sketch, Q and B each connect
through a diode to PUSH, the four other keys each connect through a diode
to their respective direction contact, and COM connects to ground. Direction
contacts are not tied together. The manufacturer's output chart confirms that
PUSH-COM closes for all four directions and center; each direction also closes
its own PUSH contact.
The rotary encoder A/B nets are assigned to the proposed P1.01/P1.02 holes;
P1.07 is reserved and unused. They remain unrouted in the placement boards;
the routing experiment adds traces for A/B, diode/key and ground. The two-key center combo is a subset
of each directional combo; verify ZMK combo priority and 2 ms timing on real
hardware rather than assuming it will distinguish them reliably.

The selector pads are labeled `GND`, `X`, `G`, `S`, `A`, and `D`; the
`Hawk-wireless` keymap uses X+G for BT0, X+S for BT1, X+A for BT2 and X+D
for USB. The selector has its own PCB and diodes. Match wires to their actual
signals rather than assuming the photographed wire colors, and confirm the
pad location, soldering access, wire strain relief and case/socket clearance
before routing or fabrication. No selector is populated on the right half.

The Alps direction mapping follows the manufacturer's mounting-side drawing:
up/A uses the lower contact, left/B the right contact, down/C the upper
contact, and right/D the left contact. The 1.2 mm locating hole lies within
the drawing's 1.1-1.2 mm range. Reference:
[Alps Alpine RKJXT1F42001](https://tech.alpsalpine.com/e/products/detail/RKJXT1F42001/).
The reference header numbering and hole coordinates were also cross-checked against
Chris Trotter's [RKJXT breakout](https://github.com/christrotter/rkjxt-mini-breakout)
(the reference design is described as untested; its schematic states CC BY 4.0).
The locating hole matches the 1.2 mm non-plated holes in the repository's
`gerber/Gerber_Y4.zip` Alps board; the separate reference calls the same
position pad 11, but it is mechanical here. Confirm the installed switch
orientation, mounting and clearance
with the actual case and part before routing. The diode locations are a review
grid, not verified clearance from the switch terminals or case. Verify BAV70
polarity against the chosen parts before assembly.

Socket geometry has only been checked in KiCad, not against physical parts.
The selected socket is **Kailh CPG151101S11**. Its two socket holes and
lands correspond to the published
[reversible MX footprint](https://github.com/ceoloide/ergogen-footprints/blob/main/switch_mx.js):
the opposite-face pattern is rotated 180 degrees, and the two switch nets are
swapped because the switch is non-polarized. The socket holes are 3.05 mm;
the [Kailh specification](https://www.kailhswitch.com/uploads/15927/files/CPG151101S11-16.pdf)
uses a 1.6 mm PCB. The center hole is 4.3 mm, larger than the 4.0 mm
MX reference; switch retention and case fit still need checking with actual
parts. These comparisons do not verify socket-body or case clearance.
The controller side-select pattern is not a verified reversible electrical
circuit. The newer power experiment uses a 2-pin JST-PH receptacle (e.g. B2B-PH-K or
S2B-PH-K-S) installed in either adjacent pair of the three 2.0 mm-pitch holes,
marked - / + / -. The **two-pin receptacle itself** is soldered in the
appropriate position; it is not a three-pin receptacle accepting the plug in
two positions. Check the actual battery polarity with a meter before
soldering the connector: positive must reach the middle hole. Install only
one socket per half, and recheck polarity before connecting a cell.

The provisional power switch is C&K/Littelfuse PCM12SMTR, SPDT, 0.3 A at
6 V DC. Its common connects to battery positive, and one throw connects to the
controller RAW/B+ net; the other is unconnected. A switch is fitted on the
assembled underside only. Off disconnects the battery from the controller and
its charger; USB may still power the controller, and the battery charges only
with the switch on. The 300 mA rating is inadequate for the nice!nano's
optional approximately 500 mA boost charging mode: **do not enable boost**
with this switch. Verify expected current, switch rating, polarity and
battery protection before assembly.
The selected battery target is one protected, rechargeable 3.7 V LiPo per
half, 100-500 mAh, with nice!nano boost charging **disabled**. Select a specific
cell whose datasheet permits the actual charge current and voltage, and verify
its protection circuit, connector polarity, dimensions and case clearance.
See the [nice!nano battery guidance](https://nicekeyboards.com/docs/nice-nano/).
Do not treat the capacity range alone as proof that a particular cell is safe.
The reset is a provisional 2-pin 6.5 mm-pitch normally-open tactile switch,
e.g. APEM MJTP1243, between RST and GND, fitted on the assembled top only.
Physical switch dimensions, connector body and insertion clearance, case
fit, switch actuation, solder access, controller orientation and polarity
still need verification against actual parts on both halves.
Confirm the shape and component fit on both halves and perform electrical and
manufacturing checks before ordering.

KiCad 7 DRC reported 18 missing-library warnings and 53 unconnected items for
the socket review; the controller review before its mask changes reported 19
library warnings and 98 unconnected items. These are deliberately unrouted boards. No
physical-clearance violations were reported in those checks, which do not
validate component fit or the final design.
The Alps review has 25 generated-footprint library warnings and 114 unconnected
items; no physical-clearance categories were reported. It is also unrouted;
component bodies, case and soldering access are not validated by DRC.
The selector review has 26 generated-footprint library warnings and 120
unconnected items, with no physical-clearance categories reported. This is not
a passing electrical DRC or proof of component-body and case clearance.
The experimental routed board reports 26 generated-footprint library
warnings and no other categories in KiCad's board-only DRC. This does **not**
validate missing footprints or netless controller holes. As a limited check,
simulating each of the two sets of solder bridges individually also reported
only those 26 warnings. Freerouting also warned about non-45-degree traces;
the routing remains an experiment, not a finished production layout.
The common routing already connects both faces' socket pads and both sets of
controller bridge pads: for the right assembly, sockets are on B.Cu and the
controller bridges are selected on F.Cu. The right-only view omits left-only
components, not their copper and drilled holes in the shared bare board.
Actual bridge solderability, schematic correctness,
connector polarity, physical fit and both assemblies remain unverified.

The newer power-routing review is separate from that earlier experiment.
Its controller bridge holes are still deliberately netless; passing board-only
checks does not verify the power circuit, actual switch operation, current
capacity or physical fit.
KiCad board-only DRC on the earlier unfilled routed review, and with each bridge selection
simulated in turn, reports only 29 generated-footprint library warnings.
The experimental battery and switched-RAW traces are as narrow as 0.2 mm;
review conductor, via and connector current capacity before fabrication.
Simply widening all of these tracks to 0.25 mm introduces clearance errors;
improving them requires rerouting, not a blanket width change.
The filled ground review uses 0.3 mm zone clearance, 0.3 mm thermal gaps and
spokes, and the board's edge-clearance rules. Controller jumper pad mask
openings were widened to expose the 0.224 mm copper gaps on both faces.
The bare filled board therefore reports 48 intentional `solder_mask_bridge`
DRC errors (24 per face) in addition to 29 generated-footprint library
warnings. With one complete side of bridges simulated, 24 mask-bridge errors
remain for the unselected side. Do not ignore other mask-bridge errors or
globally disable this check. Assembly must bridge **only the controller's
populated face**, leaving the other face open; verify each connection and
short with a meter. The openings and physical soldering must still be checked
with the actual header and PCB fabrication process. These checks do not
verify controller orientation, case fit or battery safety. Refill the zones
in KiCad after any board edits and rerun DRC.

The firmware now uses 18 real GPIO inputs per half and a right-side matrix
transform offset of 18. The configuration tracks ZMK `main`; neither a
successful firmware build nor key behavior on hardware has been verified.

To regenerate the reference, install `cadquery-ocp` and `Pillow` in a Python
environment, then run `python pcb/extract_hawk_geometry.py` followed by
`python pcb/render_hawk_reference.py` from the repository root. Run
`python pcb/build_hawk_placement.py` using KiCad's `pcbnew` Python environment
to regenerate the mechanical review board. Run `python pcb/build_hawk_sockets.py`
to add the provisional sockets and `python pcb/build_hawk_controller.py` to add
the controller review. Run `python pcb/build_hawk_alps.py` to add the Alps
review and `python pcb/build_hawk_selector.py` to add the selector pads.
Run `python -m unittest discover -s pcb -p 'test_hawk*.py'` to check the
review geometry and combo nets. Run `python pcb/render_hawk_current.py` to
regenerate the latest placement preview. The earlier previews can be regenerated with
`python pcb/render_hawk_placement.py` and `python pcb/render_hawk_sockets.py`
in an environment with both `pcbnew` and `Pillow`.

The saved `hawk-routing-experiment.ses` is the input for
`python pcb/import_hawk_routing.py pcb/hawk-routing-experiment.ses`; render the
result with `python pcb/render_hawk_current.py --routing`.
Render the right assembly with `python pcb/render_hawk_current.py --routing --right`.
For a new routing
experiment, `python pcb/export_hawk_routing.py <output-directory>` exports
the placement with temporary mounting-hole and solder-gap keepouts. The saved
session was generated offline with Freerouting 2.6.0 using those inputs,
20 maximum passes and optimization disabled.
Rerouting is not a substitute for checking the resulting board in KiCad.

To rebuild the newer power review, run `python pcb/build_hawk_power.py`, then
`python pcb/import_hawk_routing.py pcb/hawk-power-routing.ses --board
pcb/hawk-power-review.kicad_pcb --output pcb/hawk-power-routing.kicad_pcb`.
Render with `python pcb/render_hawk_current.py --routing --power` and add
`--right` for the other assembly. To generate a fresh routing input, use
`python pcb/export_hawk_routing.py <output-directory> --board
pcb/hawk-power-review.kicad_pcb`.
Then run `python pcb/fill_hawk_ground.py` to generate and fill the latest
ground-plane review.
