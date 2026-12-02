#!/usr/bin/env python3
"""Bake right-angle element rotations into a Blockbench-style model JSON file."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from itertools import product
from pathlib import Path
from typing import Any


class ConversionError(ValueError):
    """Raised when an element rotation cannot be represented by an axis-aligned cube."""


FACE_VECTORS = {
    "east": (1, 0, 0),
    "west": (-1, 0, 0),
    "up": (0, 1, 0),
    "down": (0, -1, 0),
    "south": (0, 0, 1),
    "north": (0, 0, -1),
}
VECTOR_FACES = {vector: face for face, vector in FACE_VECTORS.items()}
FACE_CORNERS = {
    "down": ((-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1)),
    "up": ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)),
    "north": ((1, 1, -1), (1, -1, -1), (-1, -1, -1), (-1, 1, -1)),
    "south": ((-1, 1, 1), (-1, -1, 1), (1, -1, 1), (1, 1, 1)),
    "west": ((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)),
    "east": ((1, 1, 1), (1, -1, 1), (1, -1, -1), (1, 1, -1)),
}
ROTATION_KEYS = {"x", "y", "z"}


def _number(value: Any, description: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConversionError(f"{description} must be a number")
    if not math.isfinite(value):
        raise ConversionError(f"{description} must be finite")
    return float(value)


def _vector(value: Any, description: str) -> tuple[float, float, float]:
    if not isinstance(value, list) or len(value) != 3:
        raise ConversionError(f"{description} must contain three numbers")
    return tuple(_number(component, description) for component in value)


def _quarter_turns(angle: Any, description: str) -> int:
    degrees = _number(angle, description)
    turns = round(degrees / 90)
    if not math.isclose(degrees, turns * 90, rel_tol=0, abs_tol=1e-7):
        raise ConversionError(
            f"{description} is {degrees:g} degrees; only multiples of 90 can be baked"
        )
    return turns % 4


def _rotation_parts(rotation: Any) -> tuple[tuple[int, int, int], tuple[float, float, float]]:
    if not isinstance(rotation, dict):
        raise ConversionError("rotation must be an object")

    if ROTATION_KEYS.intersection(rotation):
        angles = tuple(
            _quarter_turns(rotation.get(axis, 0), f"rotation.{axis}")
            for axis in ("x", "y", "z")
        )
    elif "axis" in rotation and "angle" in rotation:
        axis = rotation["axis"]
        if not isinstance(axis, str) or axis not in ROTATION_KEYS:
            raise ConversionError(f"unsupported rotation axis: {axis!r}")
        angle = _quarter_turns(rotation["angle"], "rotation.angle")
        angles_list = [0, 0, 0]
        angles_list["xyz".index(axis)] = angle
        angles = tuple(angles_list)
    else:
        raise ConversionError("rotation must use x/y/z or axis/angle fields")

    if "origin" not in rotation:
        if any(angles):
            raise ConversionError("a non-zero rotation must specify its origin")
        origin = (0.0, 0.0, 0.0)
    else:
        origin = _vector(rotation["origin"], "rotation.origin")
    return angles, origin


def _rotate_vector(
    vector: tuple[float, float, float], turns: tuple[int, int, int]
) -> tuple[float, float, float]:
    x, y, z = vector
    # Apply the model's x, then y, then z rotations using right-handed axes.
    for axis, quarter_turns in zip("xyz", turns):
        for _ in range(quarter_turns):
            if axis == "x":
                x, y, z = x, -z, y
            elif axis == "y":
                x, y, z = z, y, -x
            else:
                x, y, z = -y, x, z
    return x, y, z


def _clean_number(value: float) -> int | float:
    rounded = round(value)
    if math.isclose(value, rounded, rel_tol=0, abs_tol=1e-9):
        return int(rounded)
    return value


def _bake_bounds(
    start: Any,
    end: Any,
    origin: tuple[float, float, float],
    turns: tuple[int, int, int],
) -> tuple[list[int | float], list[int | float]]:
    start_vector = _vector(start, "from")
    end_vector = _vector(end, "to")
    ranges = [
        (min(start_vector[axis], end_vector[axis]), max(start_vector[axis], end_vector[axis]))
        for axis in range(3)
    ]
    transformed = []
    for corner in product(*ranges):
        relative = tuple(corner[axis] - origin[axis] for axis in range(3))
        rotated = _rotate_vector(relative, turns)
        transformed.append(tuple(rotated[axis] + origin[axis] for axis in range(3)))

    baked_from = [
        _clean_number(min(point[axis] for point in transformed)) for axis in range(3)
    ]
    baked_to = [
        _clean_number(max(point[axis] for point in transformed)) for axis in range(3)
    ]
    return baked_from, baked_to


def _bake_faces(
    faces: Any, turns: tuple[int, int, int]
) -> dict[str, Any]:
    if not isinstance(faces, dict):
        raise ConversionError("faces must be an object")

    baked_faces = {}
    for face, face_data in faces.items():
        if face not in FACE_VECTORS:
            baked_faces[face] = face_data
            continue
        destination_vector = _rotate_vector(FACE_VECTORS[face], turns)
        destination = VECTOR_FACES[tuple(int(component) for component in destination_vector)]
        if destination in baked_faces:
            raise ConversionError(f"multiple faces map to {destination!r}")
        if not isinstance(face_data, dict):
            raise ConversionError(f"face {face!r} must be an object")

        corner_indices = {
            corner: index for index, corner in enumerate(FACE_CORNERS[destination])
        }
        transformed_indices = [
            corner_indices[
                tuple(int(component) for component in _rotate_vector(corner, turns))
            ]
            for corner in FACE_CORNERS[face]
        ]
        uv_rotation = _quarter_turns(face_data.get("rotation", 0), f"faces.{face}.rotation")
        shifted_rotation = (uv_rotation - transformed_indices[0]) % 4
        for source_index, destination_index in enumerate(transformed_indices):
            if (uv_rotation + source_index - destination_index) % 4 != shifted_rotation:
                raise ConversionError(f"face {face!r} rotation is not a quarter turn")

        baked_face = dict(face_data)
        if "rotation" in face_data or shifted_rotation:
            baked_face["rotation"] = shifted_rotation * 90
        baked_faces[destination] = baked_face
    return baked_faces


def bake_element(element: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of one rotated element with its bounds and face keys baked."""
    if "rotation" not in element:
        return element

    turns, origin = _rotation_parts(element["rotation"])
    baked = dict(element)
    baked["from"], baked["to"] = _bake_bounds(
        element.get("from"), element.get("to"), origin, turns
    )
    if "faces" in element:
        baked["faces"] = _bake_faces(element["faces"], turns)
    del baked["rotation"]
    return baked


def _skip_whitespace(source: str, position: int) -> int:
    while position < len(source) and source[position].isspace():
        position += 1
    return position


def _element_spans(source: str) -> list[tuple[int, int, dict[str, Any]]]:
    decoder = json.JSONDecoder()
    position = _skip_whitespace(source, 0)
    if position >= len(source) or source[position] != "{":
        raise ConversionError("model JSON must be an object")
    position += 1

    while True:
        position = _skip_whitespace(source, position)
        if position >= len(source) or source[position] == "}":
            break
        key, key_end = decoder.raw_decode(source, position)
        if not isinstance(key, str):
            raise ConversionError("model object keys must be strings")
        position = _skip_whitespace(source, key_end)
        if position >= len(source) or source[position] != ":":
            raise ConversionError("invalid model JSON object")
        value_start = _skip_whitespace(source, position + 1)
        value, value_end = decoder.raw_decode(source, value_start)

        if key == "elements":
            if not isinstance(value, list):
                raise ConversionError("model elements must be an array")
            cursor = _skip_whitespace(source, value_start)
            if source[cursor] != "[":
                raise ConversionError("invalid model elements array")
            cursor += 1
            spans = []
            for index in range(len(value)):
                start = _skip_whitespace(source, cursor)
                element, end = decoder.raw_decode(source, start)
                if not isinstance(element, dict):
                    raise ConversionError(f"element {index} must be an object")
                spans.append((start, end, element))
                cursor = _skip_whitespace(source, end)
                if index + 1 < len(value):
                    if source[cursor] != ",":
                        raise ConversionError("invalid model elements array")
                    cursor += 1
            return spans

        position = _skip_whitespace(source, value_end)
        if position < len(source) and source[position] == ",":
            position += 1
        elif position < len(source) and source[position] != "}":
            raise ConversionError("invalid model JSON object")

    raise ConversionError("model JSON has no elements array")


def _is_scalar(value: Any) -> bool:
    return value is None or isinstance(value, (str, int, float, bool))


def _can_inline(value: dict[str, Any]) -> bool:
    return all(
        _is_scalar(item)
        or (isinstance(item, list) and all(_is_scalar(component) for component in item))
        for item in value.values()
    )


def _render_json(value: Any, level: int, newline: str) -> str:
    if isinstance(value, dict):
        if not value:
            return "{}"
        entries = [
            f"{json.dumps(key, ensure_ascii=False)}: "
            f"{_render_json(item, level + 1, newline)}"
            for key, item in value.items()
        ]
        if _can_inline(value):
            return "{" + ", ".join(entries) + "}"
        indent = "\t" * (level + 1)
        return "{" + newline + indent + ("," + newline + indent).join(entries) + newline + (
            "\t" * level
        ) + "}"

    if isinstance(value, list):
        if not value or all(_is_scalar(item) for item in value):
            return "[" + ", ".join(
                json.dumps(item, ensure_ascii=False, allow_nan=False) for item in value
            ) + "]"
        indent = "\t" * (level + 1)
        items = [_render_json(item, level + 1, newline) for item in value]
        return "[" + newline + indent + ("," + newline + indent).join(items) + newline + (
            "\t" * level
        ) + "]"

    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def convert_text(source: str) -> tuple[str, int]:
    """Bake supported element rotations, preserving untouched source formatting."""
    document = json.loads(source)
    if not isinstance(document, dict) or not isinstance(document.get("elements"), list):
        raise ConversionError("model JSON must contain an elements array")

    spans = _element_spans(source)
    newline = "\r\n" if "\r\n" in source else "\n"
    parts = []
    cursor = 0
    converted = 0
    for index, (start, end, element) in enumerate(spans):
        parts.append(source[cursor:start])
        if "rotation" in element:
            try:
                baked = bake_element(element)
            except ConversionError as error:
                raise ConversionError(f"element {index}: {error}") from error
            parts.append(_render_json(baked, 2, newline))
            converted += 1
        else:
            parts.append(source[start:end])
        cursor = end
    parts.append(source[cursor:])
    return "".join(parts), converted


def _write_atomically(path: Path, content: bytes) -> None:
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{path.name}.", suffix=".tmp", dir=path.parent, delete=False
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bake right-angle element rotations into a block model JSON file."
    )
    parser.add_argument("model", type=Path, help="path to the model JSON file (modified in place)")
    parser.add_argument(
        "--dry-run", action="store_true", help="report changes without writing the file"
    )
    arguments = parser.parse_args(argv)
    path = arguments.model.expanduser()

    try:
        original_bytes = path.read_bytes()
        has_bom = original_bytes.startswith(b"\xef\xbb\xbf")
        source = original_bytes.decode("utf-8-sig")
        converted_text, converted_count = convert_text(source)
        if not converted_count:
            print(f"No element rotations found in {path}")
            return 0
        if arguments.dry_run:
            print(f"Would bake {converted_count} element rotation(s) in {path}")
            return 0
        output = converted_text.encode("utf-8")
        if has_bom:
            output = b"\xef\xbb\xbf" + output
        _write_atomically(path, output)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ConversionError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Baked {converted_count} element rotation(s) in {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
