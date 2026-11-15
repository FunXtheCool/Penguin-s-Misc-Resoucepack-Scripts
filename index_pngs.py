#!/usr/bin/env python3
"""Convert non-indexed PNG images in a directory tree to indexed PNGs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image


def index_png(path: Path) -> bool:
    """Convert one PNG to palette mode in place; return whether it was converted."""
    with Image.open(path) as image:
        if image.mode == "P":
            return False

        rgba = image.convert("RGBA")
        colors = rgba.getcolors(maxcolors=256)
        if colors is not None:
            palette_colors = [color for _, color in colors]
            color_indices = {
                color: index for index, color in enumerate(palette_colors)
            }
            indexed = Image.new("P", rgba.size)
            palette = [component for color in palette_colors for component in color[:3]]
            indexed.putpalette(palette + [0] * (768 - len(palette)))
            indexed.putdata([color_indices[color] for color in rgba.getdata()])
            if any(color[3] < 255 for color in palette_colors):
                indexed.info["transparency"] = bytes(
                    color[3] for color in palette_colors
                )
        else:
            indexed = rgba.quantize(colors=256, method=Image.Quantize.FASTOCTREE)

        indexed.save(path, format="PNG", optimize=True)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert non-indexed PNG images under a directory to indexed PNGs."
    )
    parser.add_argument("path", type=Path, help="directory to search recursively")
    arguments = parser.parse_args(argv)
    root = arguments.path.expanduser()

    if not root.is_dir():
        print(f"Error: not a directory: {root}", file=sys.stderr)
        return 1

    converted = 0
    failures = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() != ".png":
            continue
        try:
            if index_png(path):
                print(f"Indexed: {path}")
                converted += 1
        except OSError as error:
            print(f"Error processing {path}: {error}", file=sys.stderr)
            failures += 1

    print(f"Indexed {converted} PNG file(s); {failures} error(s).")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
