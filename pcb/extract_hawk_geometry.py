#!/usr/bin/env python3
"""Extract a non-fabrication mechanical reference from the Hawk STEP model."""

import csv
import math
from pathlib import Path

from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.Bnd import Bnd_Box
from OCP.GeomAbs import GeomAbs_Plane
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_WIRE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


OUTPUT = Path(__file__).resolve().parent
STEP = OUTPUT.parent / "p-hbhes-pcb-01.stp"


def bounds(shape):
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    return box.GetXMin(), box.GetZMin(), box.GetXMax(), box.GetZMax()


def lower_face(shape):
    explorer = TopExp_Explorer(shape, TopAbs_FACE)
    matches = []
    while explorer.More():
        face = TopoDS.Face(explorer.Current())
        surface = BRepAdaptor_Surface(face)
        if surface.GetType() == GeomAbs_Plane:
            plane = surface.Plane()
            if abs(plane.Axis().Direction().Y()) > 0.999 and abs(plane.Location().Y() - 6.5) < 0.001:
                matches.append(face)
        explorer.Next()
    if len(matches) != 1:
        raise ValueError(f"Expected one lower face at Y=6.5, found {len(matches)}")
    return matches[0]


def face_wires(face):
    explorer = TopExp_Explorer(face, TopAbs_WIRE)
    result = []
    while explorer.More():
        result.append(TopoDS.Wire(explorer.Current()))
        explorer.Next()
    return result


def outline_points(wire):
    explorer = BRepTools_WireExplorer(wire)
    points = []
    while explorer.More():
        edge = explorer.Current()
        curve = BRepAdaptor_Curve(edge)
        start, end = curve.FirstParameter(), curve.LastParameter()
        first, last = curve.Value(start), curve.Value(end)
        chord = first.Distance(last)
        count = max(2, math.ceil(chord / 0.25) + 1)
        params = [start + (end - start) * i / (count - 1) for i in range(count)]
        if edge.Orientation() == TopAbs_REVERSED:
            params.reverse()
        segment = [(curve.Value(t).X(), -curve.Value(t).Z()) for t in params]
        if points and math.dist(points[-1], segment[0]) > 0.01:
            raise ValueError("STEP outline edges are not connected in wire order")
        points.extend(segment if not points else segment[1:])
        explorer.Next()
    if len(points) < 3 or math.dist(points[0], points[-1]) > 0.01:
        raise ValueError("STEP outline is not closed")
    return points[:-1]


def main():
    reader = STEPControl_Reader()
    if reader.ReadFile(str(STEP)).name != "IFSelect_RetDone":
        raise ValueError(f"Could not read {STEP}")
    if not reader.TransferRoots():
        raise ValueError("Could not transfer STEP geometry")
    wires = face_wires(lower_face(reader.OneShape()))
    outer = max(wires, key=lambda w: (bounds(w)[2] - bounds(w)[0]) * (bounds(w)[3] - bounds(w)[1]))
    points = outline_points(outer)

    holes = []
    for wire in wires:
        if wire.IsSame(outer):
            continue
        x1, z1, x2, z2 = bounds(wire)
        width, height = x2 - x1, z2 - z1
        if abs(width - 5.0) < 0.01 and abs(height - 5.0) < 0.01:
            holes.append(((x1 + x2) / 2, -(z1 + z2) / 2))
    if len(holes) != 10:
        raise ValueError(f"Expected ten 5 mm case holes, found {len(holes)}")

    OUTPUT.mkdir(exist_ok=True)
    with (OUTPUT / "hawk-step-lower-outline-reference.dxf").open("w", encoding="ascii") as f:
        def pair(code, value):
            f.write(f"{code}\n{value}\n")

        pair(0, "SECTION")
        pair(2, "ENTITIES")
        pair(0, "LWPOLYLINE")
        pair(8, "OUTLINE_REFERENCE")
        pair(90, len(points))
        pair(70, 1)
        for x, y in points:
            pair(10, f"{x:.5f}")
            pair(20, f"{y:.5f}")
        for x, y in sorted(holes):
            pair(0, "CIRCLE")
            pair(8, "CASE_HOLES_REFERENCE")
            pair(10, f"{x:.5f}")
            pair(20, f"{y:.5f}")
            pair(40, "2.5")
        pair(0, "ENDSEC")
        pair(0, "EOF")

    with (OUTPUT / "hawk-step-case-holes-reference.csv").open("w", newline="", encoding="ascii") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["x_mm", "y_mm", "diameter_mm"])
        for x, y in sorted(holes):
            writer.writerow([f"{x:.4f}", f"{y:.4f}", "5.0000"])
    print(f"Extracted {len(points)} outline vertices and {len(holes)} case holes")
    print("Reference geometry only: does not include the power-switch extension.")


if __name__ == "__main__":
    main()
