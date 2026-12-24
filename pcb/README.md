# Hawk PCB reconstruction

These are mechanical references for rebuilding the left Hawk PCB, not a
finished PCB or fabrication files. The original editable board and routing
session were not recovered.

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
  mirrored placeholder pin nets; no bridge is preconnected or routed.

The same bare board must support both halves: switches, controller and reset on
the assembled top; sockets, power, diodes, battery and selector connections on
the assembled underside. The Alps is populated on the left only. The key
markers do not specify socket orientation or pad locations.

The previous session's final socket rotations were S: 99 degrees, X: 279
degrees, ESC: 339 degrees, and TAB: 231.8 degrees in its layout convention.
These are used in the socket review. The previous session also recorded the
user's approval for the reverse-face switch to rotate 180 degrees, changing two
socket-hole positions from the supplied STEP model. Check case clearance for
both configurations.

The user selected nice!nano V2 as the controller reference. The header pin
numbers are provisional: verify the actual pinout, power, reset and the
three extra center GPIO pads before assigning electrical functions. Confirm
that the selected sockets, the controller and the solder bridges are physically
accessible and fit together on both faces. Bridging both faces or using a
wrong pin mapping could damage the controller or battery.

Socket geometry has only been checked in KiCad, not against physical parts.
The controller side-select pattern is an unrouted concept, not a verified
reversible electrical circuit. Alps, reset, power, battery, selector and diode
footprints, electrical connections and routing still need reconstruction.
Confirm the shape and component fit on both halves and perform electrical and
manufacturing checks before ordering.

KiCad 7 DRC reports 18 missing-library warnings and 53 unconnected items for
the socket review; the controller review reports 19 library warnings and 77
unconnected items. These are deliberately unrouted boards. No
physical-clearance violations were reported in those checks, which do not
validate component fit or the final design.

To regenerate the reference, install `cadquery-ocp` and `Pillow` in a Python
environment, then run `python pcb/extract_hawk_geometry.py` followed by
`python pcb/render_hawk_reference.py` from the repository root. Run
`python pcb/build_hawk_placement.py` using KiCad's `pcbnew` Python environment
to regenerate the mechanical review board. Run `python pcb/build_hawk_sockets.py`
to add the provisional sockets and `python pcb/build_hawk_controller.py` to add
the controller review. Run `python pcb/test_hawk_sockets.py` and
`python pcb/test_hawk_controller.py` to check their geometry. The previews can be regenerated with
`python pcb/render_hawk_placement.py` and `python pcb/render_hawk_sockets.py`
in an environment with both `pcbnew` and `Pillow`.
