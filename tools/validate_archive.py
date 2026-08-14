#!/usr/bin/env python3
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path


HEADERS = ["日期", "商家", "金额", "原文件名", "归档文件名", "归档时间"]
ILLEGAL = re.compile(r'[\\/:*?"<>|]')


def build_expected(manifest):
    counts = Counter()
    expected = []
    for case in manifest["cases"]:
        if case["expected_status"] == "failure":
            continue
        safe_merchant = ILLEGAL.sub("-", case["merchant"].strip())
        extension = Path(case["source"]).suffix.lower()
        base = f"{case['date']}_{safe_merchant}_{case['amount']}"
        key = (case["date"][:7], base, extension)
        counts[key] += 1
        suffix = "" if counts[key] == 1 else f"_{counts[key]:02d}"
        archive_name = f"{base}{suffix}{extension}"
        year, month, _ = case["date"].split("-")
        expected.append(
            {
                "date": case["date"],
                "merchant": case["merchant"],
                "csv_merchant": case.get("csv_merchant", case["merchant"]),
                "amount": case["amount"],
                "source": case["source"],
                "archive_name": archive_name,
                "relative_path": str(Path(year) / month / archive_name),
            }
        )
    return expected


def read_month_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != HEADERS:
            raise ValueError(f"unexpected CSV headers in {path}: {reader.fieldnames}")
        return list(reader)


def validate_archive(root, manifest):
    errors = []
    rows_by_month = {}
    for item in build_expected(manifest):
        archived = root / item["relative_path"]
        if not archived.is_file():
            errors.append(f"missing file: {item['relative_path']}")
        month_key = item["date"][:7]
        if month_key not in rows_by_month:
            year, month = month_key.split("-")
            csv_path = root / year / month / f"票夹清单_{month_key}.csv"
            if not csv_path.is_file():
                errors.append(f"missing CSV: {csv_path.relative_to(root)}")
                rows_by_month[month_key] = []
            else:
                try:
                    rows_by_month[month_key] = read_month_rows(csv_path)
                except ValueError as exc:
                    errors.append(str(exc))
                    rows_by_month[month_key] = []
        matches = [row for row in rows_by_month[month_key] if row["归档文件名"] == item["archive_name"]]
        if len(matches) != 1:
            errors.append(f"expected one CSV row for {item['archive_name']}, found {len(matches)}")
            continue
        row = matches[0]
        expected_csv_merchant = item.get("csv_merchant", item["merchant"])
        for header, expected_value in [("日期", item["date"]), ("商家", expected_csv_merchant), ("金额", item["amount"]), ("原文件名", item["source"])]:
            if row[header] != expected_value:
                errors.append(f"{item['archive_name']} {header}: expected {expected_value!r}, got {row[header]!r}")
        if not row["归档时间"].strip():
            errors.append(f"{item['archive_name']} has empty 归档时间")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=Path("fixtures/manifest.json"))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    errors = validate_archive(args.archive, manifest)
    for error in errors:
        print("FAIL", error)
    if not errors:
        print("PASS archive matches 19 processable fixtures")
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
