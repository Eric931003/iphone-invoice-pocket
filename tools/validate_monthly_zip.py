#!/usr/bin/env python3
import argparse
import zipfile
from pathlib import Path


def _decode_member_name(name):
    try:
        return name.encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return name


def validate_zip(archive, month_folder):
    expected = sorted(
        path.name
        for path in month_folder.iterdir()
        if path.is_file() and path.suffix.lower() != ".zip"
    )
    errors = []
    try:
        with zipfile.ZipFile(archive) as handle:
            bad = handle.testzip()
            if bad:
                errors.append(f"corrupt member: {bad}")
            actual = sorted(
                Path(_decode_member_name(name)).name
                for name in handle.namelist()
                if not name.endswith("/")
            )
    except zipfile.BadZipFile:
        return ["archive is not a valid ZIP"]
    if actual != expected:
        errors.append(f"members mismatch: expected {expected}, got {actual}")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path, required=True)
    parser.add_argument("--month-folder", type=Path, required=True)
    args = parser.parse_args()
    errors = validate_zip(args.zip, args.month_folder)
    for error in errors:
        print("FAIL", error)
    if not errors:
        print("PASS monthly ZIP matches archive folder")
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
