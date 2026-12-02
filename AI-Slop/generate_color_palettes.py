"""Generate recoloring presets from color-variant texture images.

Run ``python generate_color_palettes.py --help`` for command-line options.
"""

from __future__ import annotations

import argparse
import colorsys
import json
import sys
from pathlib import Path

from PIL import Image


IMAGE_SUFFIXES = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff"}
DEFAULT_SUFFIX = ""
UNSAFE_PRESET_CHARACTERS = set('<>:"/\\|?*')

RGB = tuple[int, int, int]


def extract_opaque_colors(image_path: str | Path) -> list[RGB]:
    """Return all unique fully opaque RGB colors in an image."""
    with Image.open(image_path) as image:
        rgba = image.convert("RGBA")
        pixels = rgba.load()
        colors = set()
        for y in range(rgba.height):
            for x in range(rgba.width):
                red, green, blue, alpha = pixels[x, y]
                if alpha == 255:
                    colors.add((red, green, blue))

    if not colors:
        raise ValueError(f"{image_path} contains no fully opaque pixels.")
    return sorted(colors)


def relative_luminance(color: RGB) -> float:
    """Calculate WCAG relative luminance for an 8-bit sRGB color."""
    channels = [component / 255 for component in color]
    linear = [
        channel / 12.92
        if channel <= 0.04045
        else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def saturation(color: RGB) -> float:
    """Return HSV saturation in the range from zero to one."""
    red, green, blue = (component / 255 for component in color)
    return colorsys.rgb_to_hsv(red, green, blue)[1]


def order_colors(colors: list[RGB]) -> list[RGB]:
    """Sort colors light-to-dark, using saturation and RGB to break luminance ties."""
    return sorted(
        colors,
        key=lambda color: (-relative_luminance(color), saturation(color), color),
    )


def palette_name(image_path: Path, suffix: str) -> str:
    """Remove a required trailing filename suffix to get the preset name."""
    stem = image_path.stem
    if suffix and not stem.endswith(suffix):
        raise ValueError(
            f"Texture filename {image_path.name!r} must end with suffix "
            f"{suffix!r}; set --suffix to match this texture set."
        )

    name = stem[: -len(suffix)] if suffix else stem
    if not name or any(
        character in UNSAFE_PRESET_CHARACTERS or ord(character) < 32
        for character in name
    ):
        raise ValueError(
            f"Texture filename {image_path.name!r} does not produce a valid "
            "preset name."
        )
    return name


def saturation_warnings(name: str, colors: list[RGB]) -> list[str]:
    """Describe any adjacent light-to-dark colors that violate rising saturation."""
    warnings = []
    for lighter, darker in zip(colors, colors[1:]):
        light_saturation = saturation(lighter)
        dark_saturation = saturation(darker)
        if dark_saturation < light_saturation:
            warnings.append(
                f"{name}: saturation decreases from "
                f"#{lighter[0]:02X}{lighter[1]:02X}{lighter[2]:02X} "
                f"({light_saturation:.3f}) to "
                f"#{darker[0]:02X}{darker[1]:02X}{darker[2]:02X} "
                f"({dark_saturation:.3f}) in light-to-dark order."
            )
    return warnings


def generate_color_palettes(
    texture_directory: str | Path,
    output_path: str | Path,
    suffix: str = DEFAULT_SUFFIX,
) -> list[dict[str, object]]:
    """Generate one Presets JSON file from the images directly inside a directory."""
    source_directory = Path(texture_directory).expanduser()
    if not source_directory.is_dir():
        raise ValueError(f"Texture directory does not exist: {source_directory}")

    image_paths = sorted(
        (
            path
            for path in source_directory.iterdir()
            if path.is_file() and path.suffix.casefold() in IMAGE_SUFFIXES
        ),
        key=lambda path: path.name.casefold(),
    )
    if not image_paths:
        raise ValueError(f"No supported texture images found in {source_directory}.")

    destination = Path(output_path).expanduser()
    if destination.resolve() in {path.resolve() for path in image_paths}:
        raise ValueError("The output JSON path must not overwrite a source texture.")

    presets: list[dict[str, object]] = []
    names: set[str] = set()
    warnings: list[str] = []
    for image_path in image_paths:
        name = palette_name(image_path, suffix)
        if name.casefold() in names:
            raise ValueError(f"Duplicate preset name {name!r}.")
        names.add(name.casefold())

        colors = order_colors(extract_opaque_colors(image_path))
        warnings.extend(saturation_warnings(name, colors))
        presets.append(
            {
                "Name": name,
                "colormap": [
                    f"#{red:02X}{green:02X}{blue:02X}"
                    for red, green, blue in colors
                ],
            }
        )

    data = {"Presets": presets}
    destination.write_text(
        json.dumps(data, indent=2) + "\n",
        encoding="utf-8",
    )
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    return presets


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Extract unique opaque colors from each texture, order them "
            "light-to-dark by relative luminance, and write a recoloring "
            "Presets JSON file. Saturation is checked and reported as a warning; "
            "hue relationships are advisory."
        )
    )
    parser.add_argument(
        "texture_directory",
        type=Path,
        help="directory containing the color-variant texture images",
    )
    parser.add_argument(
        "output_json",
        type=Path,
        help="path for the generated Presets JSON file",
    )
    parser.add_argument(
        "--suffix",
        default=DEFAULT_SUFFIX,
        help=(
            "trailing filename suffix to remove when naming presets "
            f"(default: {DEFAULT_SUFFIX!r}; use an empty string to remove none)"
        ),
    )
    return parser


def main() -> int:
    parser = build_argument_parser()
    arguments = parser.parse_args()
    try:
        generate_color_palettes(
            arguments.texture_directory,
            arguments.output_json,
            arguments.suffix,
        )
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
