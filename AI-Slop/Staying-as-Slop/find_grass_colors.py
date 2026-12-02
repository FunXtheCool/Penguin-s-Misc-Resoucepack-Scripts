"""Create a horizontal grass-color image and biome index mapping."""

import argparse
import json
import sys
from pathlib import Path, PurePosixPath

from PIL import Image, ImageColor


def hex_converter(color_rgb_int):
    """Convert a decimal RGB integer to a six-digit hexadecimal color."""
    decimal_value = int(color_rgb_int)
    if not 0 <= decimal_value <= 0xFFFFFF:
        """raise ValueError(f"RGB decimal out of range: {decimal_value}")"""

    return f"#{decimal_value:06X}"


def biome_id_from_path(json_path: Path) -> str | None:
    parts = json_path.resolve().parts
    for index in range(len(parts) - 2):
        if parts[index] == "worldgen" and parts[index + 1] == "biome" and index > 0:
            biome_path = PurePosixPath(*parts[index + 2 :]).with_suffix("")
            return f"{parts[index - 1]}:{biome_path.as_posix()}"
    return None


def find_grass_colors(root: Path) -> dict[str, str]:
    biome_colors: dict[str, str] = {}
    for json_path in sorted(root.rglob("*.json")):
        biome_id = biome_id_from_path(json_path)
        if biome_id is None:
            continue

        try:
            with json_path.open(encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            print(f"Skipping {json_path}: {error}", file=sys.stderr)
            continue

        effects = data.get("effects") if isinstance(data, dict) else None
        if not isinstance(effects, dict) or "grass_color" not in effects:
            continue

        color = str(effects["grass_color"])
        biome_colors[biome_id] = hex_converter(color)

    return biome_colors


def write_outputs(
    biome_colors: dict[str, str],
    image_path: Path,
    mapping_path: Path,
    pixel_offset: int,
) -> None:
    if pixel_offset < 0:
        raise ValueError("pixel offset must be zero or greater")

    color_indices: dict[str, int] = {}
    biome_indices: dict[str, int] = {}

    for biome_id, color in biome_colors.items():
        if color not in color_indices:
            color_indices[color] = len(color_indices)
        biome_indices[biome_id] = pixel_offset + color_indices[color] + 1

    image = Image.new("RGB", (max(1, len(color_indices)), 1), (0, 0, 0))
    for color, pixel_x in color_indices.items():
        image.putpixel((pixel_x, 0), ImageColor.getrgb(color))

    image.save(image_path)
    with mapping_path.open("w", encoding="utf-8") as file:
        json.dump(biome_indices, file, indent=2)
        file.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create a horizontal image and copy-ready biome index mapping."
    )
    parser.add_argument("directory", type=Path, help="directory to search")
    parser.add_argument(
        "--image-output",
        type=Path,
        default=Path("grass_colors.png"),
        help="output image path (default: grass_colors.png)",
    )
    parser.add_argument(
        "--mapping-output",
        type=Path,
        default=Path("grass_color_pixels.json"),
        help="output biome-to-pixel JSON path (default: grass_color_pixels.json)",
    )
    parser.add_argument(
        "--pixel-offset",
        type=int,
        default=0,
        help="last existing index; the first biome is assigned offset + 1 (default: 0)",
    )
    args = parser.parse_args()

    if not args.directory.is_dir():
        parser.error(f"not a directory: {args.directory}")
    if args.pixel_offset < 0:
        parser.error("--pixel-offset must be zero or greater")

    biome_colors = find_grass_colors(args.directory)
    write_outputs(biome_colors, args.image_output, args.mapping_output, args.pixel_offset)
    print(f"Saved image to {args.image_output}")
    print(f"Saved mapping to {args.mapping_output}")


if __name__ == "__main__":
    main()
