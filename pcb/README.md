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

The reconstruction still needs the switch extension, key and component
footprints, electrical connections and routing. Confirm the shape and component
fit on both halves and perform electrical and manufacturing checks before
ordering.

To regenerate the reference, install `cadquery-ocp` and `Pillow` in a Python
environment, then run `python pcb/extract_hawk_geometry.py` followed by
`python pcb/render_hawk_reference.py` from the repository root.
