"""Recolor exact pixel-art colors with a small Tkinter interface.

Install Pillow with ``python -m pip install -r requirements.txt``, then run
``python pixel_art_recolor.py``.
"""

from __future__ import annotations

import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image


HEX_COLOR_PATTERN = re.compile(r"#?([0-9a-fA-F]{6})\Z")
IMAGE_FILE_TYPES = [
    ("Image files", "*.png *.gif *.bmp *.jpg *.jpeg *.tif *.tiff"),
    ("All files", "*.*"),
]
IMAGE_SUFFIXES = {".png", ".gif", ".bmp", ".jpg", ".jpeg", ".tif", ".tiff"}


def load_presets(path: str | Path) -> dict[str, list[str]]:
    """Load named replacement-color lists from a JSON preset file."""
    data = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("The preset JSON must contain a top-level object.")

    presets_key = next((key for key in data if key.casefold() == "presets"), None)
    presets_data = data.get(presets_key) if presets_key else None
    if not isinstance(presets_data, list) or not presets_data:
        raise ValueError('The preset JSON must have a non-empty "presets" list.')

    presets: dict[str, list[str]] = {}
    for index, entry in enumerate(presets_data, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"Preset {index} must be an object.")
        fields = {key.casefold(): value for key, value in entry.items()}
        name = fields.get("name")
        color_map = fields.get("colormap")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Preset {index} needs a non-empty name.")
        name = name.strip()
        if any(
            character in '<>:"/\\|?*' or ord(character) < 32
            for character in name
        ):
            raise ValueError(
                f"Preset name {name!r} contains characters that cannot be used "
                "in a filename."
            )
        if name.casefold() in {preset_name.casefold() for preset_name in presets}:
            raise ValueError(
                f"Preset names must be unique regardless of capitalization; "
                f"{name!r} is repeated."
            )
        if isinstance(color_map, list):
            color_value = ", ".join(str(color) for color in color_map)
        elif isinstance(color_map, str):
            color_value = color_map
        else:
            raise ValueError(
                f'Preset {name!r} needs a "colormap" string or list of hex colors.'
            )

        colors = parse_colors(color_value, f"{name} replacement")
        presets[name] = [
            f"#{red:02X}{green:02X}{blue:02X}" for red, green, blue in colors
        ]
    return presets


def parse_colors(value: str, field_name: str) -> list[tuple[int, int, int]]:
    """Parse comma-, space-, or newline-separated RGB hex colors."""
    tokens = [token for token in re.split(r"[\s,]+", value.strip()) if token]
    if not tokens:
        raise ValueError(f"Enter at least one {field_name} color.")

    colors = []
    for token in tokens:
        match = HEX_COLOR_PATTERN.fullmatch(token)
        if match is None:
            raise ValueError(
                f"Invalid {field_name} color {token!r}. Use 6-digit hex, "
                "for example #80A040."
            )
        number = int(match.group(1), 16)
        colors.append((number >> 16, (number >> 8) & 0xFF, number & 0xFF))
    return colors


def parse_preset_colors(
    source_colors: list[tuple[int, int, int]],
    presets: dict[str, list[str]],
) -> dict[str, list[tuple[int, int, int]]]:
    """Parse and validate all preset maps before writing any output files."""
    if not presets:
        raise ValueError("Load a preset JSON file first.")
    if len(set(source_colors)) != len(source_colors):
        raise ValueError("The source color list cannot contain duplicates.")

    parsed_presets = {}
    for name, color_values in presets.items():
        target_colors = parse_colors(", ".join(color_values), f"{name} replacement")
        if len(source_colors) != len(target_colors):
            raise ValueError(
                f"Preset {name!r} has {len(target_colors)} replacement colors, "
                f"but the source list has {len(source_colors)}."
            )
        parsed_presets[name] = target_colors
    return parsed_presets


def recolor_image(
    input_path: str | Path,
    output_path: str | Path,
    source_colors: list[tuple[int, int, int]],
    target_colors: list[tuple[int, int, int]],
) -> int:
    """Replace exact RGB matches and return the number of pixels changed."""
    if len(source_colors) != len(target_colors):
        raise ValueError(
            "The source and replacement lists must contain the same number "
            "of colors."
        )
    if len(set(source_colors)) != len(source_colors):
        raise ValueError("The source color list cannot contain duplicates.")

    input_file = Path(input_path).expanduser().resolve()
    output_file = Path(output_path).expanduser().resolve()
    if input_file == output_file:
        raise ValueError("Choose an output path different from the input image.")

    replacements = dict(zip(source_colors, target_colors))
    with Image.open(input_file) as image:
        image.load()
        rgba = image.convert("RGBA")
        recolored_pixels = []
        changed_pixels = 0
        pixels = rgba.load()
        for y in range(rgba.height):
            for x in range(rgba.width):
                red, green, blue, alpha = pixels[x, y]
                replacement = replacements.get((red, green, blue))
                if replacement is None:
                    recolored_pixels.append((red, green, blue, alpha))
                else:
                    recolored_pixels.append((*replacement, alpha))
                    changed_pixels += 1

        rgba.putdata(recolored_pixels)
        if output_file.suffix.lower() in {".jpg", ".jpeg"}:
            rgba = rgba.convert("RGB")
        rgba.save(output_file)
    return changed_pixels


def recolor_all_presets(
    input_path: str | Path,
    output_directory: str | Path,
    source_colors: list[tuple[int, int, int]],
    presets: dict[str, list[tuple[int, int, int]]],
) -> list[Path]:
    """Create one prefixed PNG for every already-validated preset."""
    input_file = Path(input_path).expanduser()
    output_dir = Path(output_directory).expanduser()
    output_paths = []
    for name, target_colors in presets.items():
        output_path = output_dir / f"{name}_{input_file.stem}.png"
        recolor_image(input_file, output_path, source_colors, target_colors)
        output_paths.append(output_path)
    return output_paths


def list_images(
    directory: str | Path,
    excluded_directory: str | Path | None = None,
) -> list[Path]:
    """Return supported image files recursively, optionally skipping an output folder."""
    input_directory = Path(directory).expanduser()
    if not input_directory.is_dir():
        raise ValueError(f"Choose an existing image folder: {input_directory}")

    source_root = input_directory.resolve()
    excluded_root = None
    if excluded_directory is not None:
        candidate = Path(excluded_directory).expanduser().resolve()
        if source_root in candidate.parents:
            excluded_root = candidate
    image_paths = []
    for path in input_directory.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        resolved_path = path.resolve()
        if excluded_root is not None and (
            resolved_path == excluded_root or excluded_root in resolved_path.parents
        ):
            continue
        image_paths.append(path)

    image_paths.sort(
        key=lambda path: path.relative_to(input_directory).as_posix().casefold()
    )
    if not image_paths:
        raise ValueError(f"No supported images found in {input_directory}.")
    return image_paths


def validate_folder_output(
    input_directory: str | Path,
    output_directory: str | Path,
) -> None:
    """Prevent a folder output from overwriting the source images."""
    source = Path(input_directory).expanduser().resolve()
    output = Path(output_directory).expanduser().resolve()
    if output == source:
        raise ValueError("Choose an output folder different from the source folder.")


def recolor_folder(
    input_directory: str | Path,
    output_directory: str | Path,
    source_colors: list[tuple[int, int, int]],
    target_colors: list[tuple[int, int, int]],
) -> list[Path]:
    """Recolor each supported image in a folder, keeping its original filename."""
    validate_folder_output(input_directory, output_directory)
    image_paths = list_images(input_directory, output_directory)
    output_dir = Path(output_directory).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)

    output_paths = []
    for image_path in image_paths:
        output_path = output_dir / image_path.relative_to(input_directory)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        recolor_image(image_path, output_path, source_colors, target_colors)
        output_paths.append(output_path)
    return output_paths


def recolor_folder_all_presets(
    input_directory: str | Path,
    output_directory: str | Path,
    source_colors: list[tuple[int, int, int]],
    presets: dict[str, list[tuple[int, int, int]]],
) -> list[Path]:
    """Recolor a folder into one preset-named subfolder per color map."""
    validate_folder_output(input_directory, output_directory)
    image_paths = list_images(input_directory, output_directory)
    output_dir = Path(output_directory); """.expanduser()"""
    output_paths = []
    for name, target_colors in presets.items():
        preset_directory = output_dir / name
        for image_path in image_paths:
            output_path = preset_directory / image_path.relative_to(input_directory)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            recolor_image(image_path, output_path, source_colors, target_colors)
            output_paths.append(output_path)
    return output_paths


class RecolorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Pixel Art Recolor")
        self.root.resizable(False, False)

        self.input_path = tk.StringVar()
        self.preset_file = tk.StringVar(value="No preset loaded")
        self.selected_preset = tk.StringVar()
        self.status = tk.StringVar(
            value="Choose an image or folder and enter matching color lists."
        )
        self.presets: dict[str, list[str]] = {}
        self.preset_json_stem = ""

        frame = ttk.Frame(root, padding=12)
        frame.grid(sticky="nsew")
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Input image or folder").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Entry(frame, textvariable=self.input_path, width=48).grid(
            row=0, column=1, padx=8, sticky="ew"
        )
        ttk.Button(frame, text="Browse image...", command=self.choose_input).grid(
            row=0, column=2
        )
        ttk.Button(
            frame, text="Browse folder...", command=self.choose_input_folder
        ).grid(row=0, column=3, padx=(8, 0))

        ttk.Button(frame, text="Load presets...", command=self.choose_presets).grid(
            row=1, column=0, sticky="w", pady=(8, 0)
        )
        ttk.Label(frame, textvariable=self.preset_file).grid(
            row=1, column=1, columnspan=2, padx=8, pady=(8, 0), sticky="w"
        )
        ttk.Label(frame, text="Preset / image filename prefix").grid(
            row=2, column=0, sticky="w", pady=(8, 0)
        )
        self.preset_combo = ttk.Combobox(
            frame, textvariable=self.selected_preset, state="readonly", width=45
        )
        self.preset_combo.grid(
            row=2, column=1, columnspan=2, padx=8, pady=(8, 0), sticky="ew"
        )
        self.preset_combo.bind("<<ComboboxSelected>>", self.apply_selected_preset)

        ttk.Label(frame, text="Source colors (6-digit hex)").grid(
            row=3, column=0, columnspan=3, sticky="w", pady=(12, 0)
        )
        self.source_text = tk.Text(frame, width=66, height=3, wrap="word")
        self.source_text.grid(row=4, column=0, columnspan=3, sticky="ew")
        self.source_text.insert("1.0", "#85735E,#7D6955,#6E5845,#614A3A,#4F382C")

        ttk.Label(frame, text="Replacement colors (same order)").grid(
            row=5, column=0, columnspan=3, sticky="w", pady=(8, 0)
        )
        self.target_text = tk.Text(frame, width=66, height=3, wrap="word")
        self.target_text.grid(row=6, column=0, columnspan=3, sticky="ew")
        self.target_text.insert("1.0", "#164B20, #2F8F3A, #A8E6A0")

        ttk.Label(
            frame,
            text="Only exact RGB matches change. Separate colors with commas, spaces, or new lines.",
        ).grid(row=7, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Button(frame, text="Recolor image(s)", command=self.recolor).grid(
            row=8, column=0, columnspan=2, pady=(12, 4)
        )
        ttk.Button(
            frame, text="Batch all presets", command=self.recolor_all
        ).grid(row=8, column=2, padx=(8, 0), pady=(12, 4))
        ttk.Label(frame, textvariable=self.status, wraplength=500).grid(
            row=9, column=0, columnspan=3, sticky="w"
        )

    def choose_input(self) -> None:
        path = filedialog.askopenfilename(filetypes=IMAGE_FILE_TYPES)
        if path:
            self.input_path.set(path)

    def choose_input_folder(self) -> None:
        path = filedialog.askdirectory(
            parent=self.root,
            title="Choose a folder containing images",
            mustexist=True,
        )
        if path:
            self.input_path.set(path)

    def choose_presets(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("JSON preset files", "*.json"), ("All files", "*.*")]
        )
        if path:
            try:
                presets = load_presets(path)
            except (OSError, ValueError, json.JSONDecodeError) as error:
                messagebox.showerror("Could not load presets", str(error), parent=self.root)
                return

            self.presets = presets
            names = list(presets)
            self.preset_combo.configure(values=names)
            self.selected_preset.set(names[0])
            self.preset_file.set(Path(path).name)
            self.preset_json_stem = Path(path).stem
            self.apply_selected_preset()

    def apply_selected_preset(self, _event: tk.Event | None = None) -> None:
        name = self.selected_preset.get()
        if name not in self.presets:
            return
        self.target_text.delete("1.0", "end")
        self.target_text.insert("1.0", ", ".join(self.presets[name]))

    def recolor(self) -> None:
        try:
            if not self.input_path.get().strip():
                raise ValueError("Choose an input image or folder.")

            source_colors = parse_colors(
                self.source_text.get("1.0", "end"), "source"
            )
            target_colors = parse_colors(
                self.target_text.get("1.0", "end"), "replacement"
            )
            input_file = Path(self.input_path.get()).expanduser()
            if input_file.is_dir():
                output_directory = filedialog.askdirectory(
                    parent=self.root,
                    title="Choose or create an output folder",
                    initialdir=str(input_file.parent),
                )
                if not output_directory:
                    return

                validate_folder_output(input_file, output_directory)
                image_paths = list_images(input_file, output_directory)
                existing_outputs = [
                    Path(output_directory) / image_path.relative_to(input_file)
                    for image_path in image_paths
                    if (
                        Path(output_directory)
                        / image_path.relative_to(input_file)
                    ).exists()
                ]
                if existing_outputs and not messagebox.askyesno(
                    "Overwrite existing images?",
                    f"{len(existing_outputs)} output image(s) already exist. "
                    "Overwrite them?",
                    parent=self.root,
                ):
                    return

                output_paths = recolor_folder(
                    input_file,
                    output_directory,
                    source_colors,
                    target_colors,
                )
                self.status.set(
                    f"Saved {len(output_paths)} recolored images to "
                    f"{output_directory}."
                )
                return
            if not input_file.is_file():
                raise ValueError(f"Input image does not exist: {input_file}")

            prefix = self.selected_preset.get().strip()
            filename = (
                f"{prefix}_{input_file.stem}.png"
                if prefix
                else f"{input_file.stem}_recolored.png"
            )
            output_path = filedialog.asksaveasfilename(
                parent=self.root,
                defaultextension=".png",
                filetypes=IMAGE_FILE_TYPES,
                initialdir=str(input_file.parent),
                initialfile=filename,
            )
            if not output_path:
                return

            changed_pixels = recolor_image(
                self.input_path.get(),
                output_path,
                source_colors,
                target_colors,
            )
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not recolor image", str(error), parent=self.root)
            self.status.set("Recoloring failed.")
            return

        self.status.set(
            f"Saved {output_path} — recolored {changed_pixels} pixels."
        )

    def recolor_all(self) -> None:
        try:
            if not self.input_path.get().strip():
                raise ValueError("Choose an input image or folder.")
            source_colors = parse_colors(
                self.source_text.get("1.0", "end"), "source"
            )
            target_presets = parse_preset_colors(source_colors, self.presets)
            input_path = Path(self.input_path.get()).expanduser()
            if not input_path.is_dir() and not input_path.is_file():
                raise ValueError(
                    f"Input image or folder does not exist: {input_path}"
                )
            output_directory = filedialog.askdirectory(
                parent=self.root,
                title=(
                    f"Choose a parent folder for {self.preset_json_stem} outputs"
                    if input_path.is_dir()
                    else "Choose a folder for the recolored preset images"
                ),
                initialdir=str(input_path.parent),
                mustexist=True,
            )
            if not output_directory:
                return

            if input_path.is_dir():
                output_root = Path(output_directory) / self.preset_json_stem
                validate_folder_output(input_path, output_root)
                image_paths = list_images(input_path, output_root)
                existing_outputs = [
                    output_root / name / image_path.relative_to(input_path)
                    for name in target_presets
                    for image_path in image_paths
                    if (
                        output_root / name / image_path.relative_to(input_path)
                    ).exists()
                ]
                if existing_outputs and not messagebox.askyesno(
                    "Overwrite existing images?",
                    f"{len(existing_outputs)} output image(s) already exist. "
                    "Overwrite them?",
                    parent=self.root,
                ):
                    return

                output_paths = recolor_folder_all_presets(
                    input_path,
                    output_root,
                    source_colors,
                    target_presets,
                )
                self.status.set(
                    f"Saved {len(output_paths)} images to {output_root} "
                    f"using {len(target_presets)} presets."
                )
                return
            input_file = input_path
            existing_outputs = [
                Path(output_directory) / f"{name}_{input_file.stem}.png"
                for name in target_presets
                if (Path(output_directory) / f"{name}_{input_file.stem}.png").exists()
            ]
            if existing_outputs and not messagebox.askyesno(
                "Overwrite existing images?",
                f"{len(existing_outputs)} output image(s) already exist. Overwrite them?",
                parent=self.root,
            ):
                return

            output_paths = recolor_all_presets(
                self.input_path.get(),
                output_directory,
                source_colors,
                target_presets,
            )
        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Could not batch recolor images",
                f"{error}\n\nIf this happened during saving, earlier preset images may already exist.",
                parent=self.root,
            )
            self.status.set("Batch recoloring failed.")
            return

        self.status.set(
            f"Saved {len(output_paths)} preset images to {output_directory}."
        )


def main() -> None:
    root = tk.Tk()
    RecolorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
