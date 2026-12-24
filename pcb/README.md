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

The same bare board must support both halves: switches, controller and reset on
the assembled top; sockets, power, diodes, battery and selector connections on
the assembled underside. The Alps is populated on the left only. The key
markers do not specify socket orientation or pad locations.

The previous session's final socket rotations were S: 99 degrees, X: 279
degrees, ESC: 339 degrees, and TAB: 231.8 degrees in its layout convention.
These values have been retained as references, but no socket footprints have
yet been reconstructed or checked.

The reconstruction still needs verified reversible component footprints,
including the revised socket rotations, selector and diodes, as well as
electrical connections and routing. Confirm the shape and component fit on
both halves and perform electrical and manufacturing checks before ordering.

To regenerate the reference, install `cadquery-ocp` and `Pillow` in a Python
environment, then run `python pcb/extract_hawk_geometry.py` followed by
`python pcb/render_hawk_reference.py` from the repository root. Run
`python pcb/build_hawk_placement.py` using KiCad's `pcbnew` Python environment
to regenerate the mechanical review board. The preview can be regenerated with
`python pcb/render_hawk_placement.py` in an environment with both `pcbnew` and
`Pillow`.
