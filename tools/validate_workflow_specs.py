#!/usr/bin/env python3
import json
import sys
from pathlib import Path


FORBIDDEN = {"get_contents_of_url", "open_url", "send_message", "upload_file"}


def validate(path):
    spec = json.loads(path.read_text(encoding="utf-8"))
    ids = [action["id"] for action in spec["actions"]]
    errors = []
    if spec.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if len(ids) != len(set(ids)):
        errors.append("action ids must be unique")
    forbidden = sorted(FORBIDDEN.intersection(action["type"] for action in spec["actions"]))
    if forbidden:
        errors.append("forbidden action types: " + ", ".join(forbidden))
    if spec.get("production_root") != "iCloud Drive/Shortcuts/票夹":
        errors.append("production_root mismatch")
    return errors


def main(argv):
    failed = False
    for raw in argv:
        path = Path(raw)
        errors = validate(path)
        if errors:
            failed = True
            print(f"FAIL {path}: {'; '.join(errors)}")
        else:
            print(f"PASS {path}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
