#!/usr/bin/env python3
"""Import a local Freerouting SES as an experimental routing review."""

import argparse
import re
from pathlib import Path

import pcbnew

from build_hawk_sockets import vec


HERE = Path(__file__).resolve().parent


def parse(text):
    tokens = re.findall(r'"[^"]*"|[()]|[^\s()]+', text)
    stack = []
    root = []
    current = root
    for token in tokens:
        if token == "(":
            child = []
            current.append(child)
            stack.append(current)
            current = child
        elif token == ")":
            if not stack:
                raise ValueError("Unexpected closing parenthesis")
            current = stack.pop()
        else:
            current.append(token[1:-1] if token.startswith('"') else token)
    if stack or len(root) != 1 or root[0][0] != "session":
        raise ValueError("Invalid Specctra session")
    return root[0]


def child(parent, name):
    matches = [item for item in parent if isinstance(item, list) and item and item[0] == name]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one {name} section, got {len(matches)}")
    return matches[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path)
    parser.add_argument("--board", type=Path, default=HERE / "hawk-selector-review.kicad_pcb")
    parser.add_argument("--output", type=Path, default=HERE / "hawk-routing-experiment.kicad_pcb")
    args = parser.parse_args()
    session = parse(args.session.read_text(encoding="utf-8"))
    routes = child(session, "routes")
    resolution = child(routes, "resolution")
    if resolution[1:] != ["um", "10"]:
        raise ValueError(f"Unsupported resolution: {resolution[1:]}")
    network = child(routes, "network_out")
    library = child(routes, "library_out")
    padstack = child(library, "padstack")
    if padstack[1] != "Via[0-1]_600:300_um":
        raise ValueError(f"Unsupported via: {padstack[1]}")

    board = pcbnew.LoadBoard(str(args.board))
    nets = {item.GetNetname(): item for item in board.GetNetsByName().values()}
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}

    def point(x, y):
        return vec(float(x) / 10000, -float(y) / 10000)

    segment_count = via_count = 0
    for net in network[1:]:
        if not isinstance(net, list) or not net or net[0] != "net" or net[1] not in nets:
            raise ValueError(f"Unknown network entry: {net[:2]}")
        for item in net[2:]:
            if item[0] == "wire":
                path = child(item, "path")
                if path[1] not in layers or len(path[3:]) < 4 or len(path[3:]) % 2:
                    raise ValueError(f"Unsupported path: {path[:3]}")
                points = [point(x, y) for x, y in zip(path[3::2], path[4::2])]
                for start, end in zip(points, points[1:]):
                    if start == end:
                        continue
                    track = pcbnew.PCB_TRACK(board)
                    track.SetStart(start)
                    track.SetEnd(end)
                    track.SetLayer(layers[path[1]])
                    track.SetWidth(pcbnew.FromMM(float(path[2]) / 10000))
                    track.SetNet(nets[net[1]])
                    board.Add(track)
                    segment_count += 1
            elif item[0] == "via" and len(item) == 4 and item[1] == padstack[1]:
                via = pcbnew.PCB_VIA(board)
                via.SetPosition(point(item[2], item[3]))
                via.SetViaType(pcbnew.VIATYPE_THROUGH)
                via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                via.SetWidth(pcbnew.FromMM(0.6))
                via.SetDrill(pcbnew.FromMM(0.3))
                via.SetNet(nets[net[1]])
                board.Add(via)
                via_count += 1
            else:
                raise ValueError(f"Unsupported routing item: {item[:2]}")

    pcbnew.SaveBoard(str(args.output), board)
    print(f"Imported {segment_count} track segments and {via_count} vias into {args.output}")


if __name__ == "__main__":
    main()
