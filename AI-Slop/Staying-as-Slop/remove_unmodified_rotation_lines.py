import argparse
import re
import subprocess
from pathlib import Path


NEEDLE = b'"rotation": {"angle": 0'
TARGET = Path("assets/handcrafted/models/block")
HUNK_HEADER = re.compile(rb"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def changed_line_numbers(diff: bytes) -> set[int]:
    changed = set()
    for line in diff.splitlines():
        match = HUNK_HEADER.match(line)
        if match is None:
            continue
        start = int(match.group(1))
        count = int(match.group(2) or b"1")
        changed.update(range(start, start + count))
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Recursively remove zero-angle rotation lines that are unchanged from HEAD."
        )
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the removals (otherwise only report what would change).",
    )
    args = parser.parse_args()

    root_result = git(Path.cwd(), "rev-parse", "--show-toplevel")
    if root_result.returncode:
        raise RuntimeError(root_result.stderr.decode(errors="replace").strip())
    root = Path(root_result.stdout.decode().strip())

    files_result = git(root, "ls-files", "-z", "--", str(TARGET))
    if files_result.returncode:
        raise RuntimeError(files_result.stderr.decode(errors="replace").strip())
    tracked_files = {
        entry.decode().replace("\\", "/")
        for entry in files_result.stdout.split(b"\0")
        if entry
    }

    removed_lines = 0
    changed_files = 0
    skipped_untracked_files = 0

    target_path = root / TARGET
    for path in target_path.rglob("*"):
        if not path.is_file() or path.suffix.lower() != ".json":
            continue
        relative_path = path.relative_to(root)
        git_path = relative_path.as_posix()
        if git_path not in tracked_files:
            skipped_untracked_files += 1
            continue

        original = path.read_bytes()
        lines = original.splitlines(keepends=True)
        matching_line_numbers = {
            index
            for index, line in enumerate(lines, start=1)
            if NEEDLE in line
        }
        if not matching_line_numbers:
            continue

        diff = git(root, "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", git_path)
        if diff.returncode:
            raise RuntimeError(
                diff.stderr.decode(errors="replace").strip()
                or f"Could not compare {git_path} with HEAD."
            )
        modified_line_numbers = changed_line_numbers(diff.stdout)
        removable_line_numbers = matching_line_numbers - modified_line_numbers
        if not removable_line_numbers:
            continue

        kept_lines = [
            line
            for index, line in enumerate(lines, start=1)
            if index not in removable_line_numbers
        ]
        removed = len(removable_line_numbers)
        changed_files += 1
        removed_lines += removed
        if args.apply:
            path.write_bytes(b"".join(kept_lines))

    action = "Removed" if args.apply else "Would remove"
    print(
        f"{action} {removed_lines} unchanged matching line(s) in {changed_files} file(s); "
        f"skipped {skipped_untracked_files} untracked JSON file(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
