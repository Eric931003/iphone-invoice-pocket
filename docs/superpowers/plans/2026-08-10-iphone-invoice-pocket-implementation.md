# 票夹 v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build, verify, sign, package, and launch the two-shortcut “票夹” v1.0.0 product for iPhone 17 Pro on iOS 26.4.1.

**Architecture:** “票夹” and “票夹月结” are built in Apple’s Shortcuts app from version-controlled workflow contracts. Field extraction runs on-device; confirmed files and a monthly CSV are stored in the user’s iCloud Drive. Python development tools generate synthetic fixtures, validate archive output, and create deterministic release manifests; no runtime server or third-party AI is shipped.

**Tech Stack:** Apple Shortcuts on macOS/iOS, official `shortcuts` CLI, Python 3.9 `unittest`, Pillow 11.3.0, ReportLab 4.5.1, pypdf 6.11.0, HTML/CSS for marketing assets, Git.

## Global Constraints

- Execute implementation in an isolated worktree created with `superpowers:using-git-worktrees`; leave `main` as the accepted design/plan baseline.
- The only release shortcuts are `票夹` and `票夹月结`.
- Production verification target is exactly iPhone 17 Pro on iOS 26.4.1 with iCloud Drive enabled.
- Accept only PDF, JPG, and PNG; do not add OFD, XML, archives, multi-invoice splitting, or other formats.
- Extract only date, merchant, and CNY amount candidates; every field requires user confirmation before saving.
- Production archive root is exactly `iCloud Drive/Shortcuts/票夹/YYYY/MM`.
- Preserve original files; never delete, move, modify, or overwrite them.
- Do not ship network actions, developer analytics, accounts, a backend, third-party AI, invoice verification, tax filing, or financial advice.
- Disclose that Apple may sync the user’s iCloud Drive; never claim that data cannot leave the device.
- Release price is RMB 29.9; revenue is not guaranteed.
- Use synthetic or fully redacted data in tests, screenshots, video, logs, and documentation.
- Do not publish an external listing or social post until the user has authenticated the account and approved the exact preview.

---

## Planned File Structure

```text
iphone-invoice-pocket/
├── README.md                         # Product overview and repository entrypoint
├── CHANGELOG.md                      # Version history
├── PRIVACY.md                        # User-facing privacy disclosure
├── KNOWN_LIMITATIONS.md              # Exact v1 exclusions and compatibility
├── requirements-dev.txt              # Fixture-generation dependencies only
├── artifacts/
│   ├── dev/                          # Unsigned development/spike exports
│   └── unsigned/                     # Unsigned production exports
├── docs/
│   ├── INSTALL.md                    # Installation and permission guide
│   ├── metrics/launch.csv            # Views/orders tracking after publication
│   ├── release/v1.0.0.md             # Release evidence and storefront URL
│   ├── testing/                       # Mac and iPhone evidence
│   ├── workflows/                    # Observed Apple-action capability record
│   └── superpowers/                  # Accepted design and implementation plan
├── fixtures/
│   ├── generated/                    # Twenty generated test files
│   └── manifest.json                 # Fixture truth data and hashes
├── marketing/
│   ├── index.html                    # Responsive product-page reference
│   ├── listing.md                    # Exact storefront copy
│   └── content/                      # Three scenario-specific launch assets
├── releases/v1.0.0/                  # Signed files, docs, manifest, checksum, ZIP
├── tests/                             # Python unit tests for development tools
├── tools/                             # Fixture, archive, workflow, and release validators
└── workflow-specs/                    # Version-controlled shortcut action contracts
```

## Task 1: Synthetic Fixture Contract

**Files:**
- Modify: `.gitignore`
- Create: `requirements-dev.txt`
- Create: `tests/test_fixture_generator.py`
- Create: `tools/generate_fixtures.py`
- Create: `fixtures/manifest.json`
- Create: `fixtures/generated/*`

**Interfaces:**
- Consumes: no earlier implementation artifacts.
- Produces: `fixtures/manifest.json` with exactly 20 ordered cases and `fixtures/generated/<source>` files used by every later acceptance task.

- [ ] **Step 1: Add development-only ignores and pinned fixture dependencies**

Append to `.gitignore`:

```gitignore
.venv/
__pycache__/
*.pyc
work/
```

Create `requirements-dev.txt`:

```text
Pillow==11.3.0
reportlab==4.5.1
pypdf==6.11.0
```

- [ ] **Step 2: Write the failing fixture-generator test**

Create `tests/test_fixture_generator.py`:

```python
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]


class FixtureGeneratorTests(unittest.TestCase):
    def test_generates_twenty_valid_contract_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            subprocess.run(
                [sys.executable, str(ROOT / "tools/generate_fixtures.py"), "--output", str(output)],
                check=True,
            )
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["schema_version"], 1)
            self.assertEqual(len(manifest["cases"]), 20)
            self.assertEqual(
                [case["category"] for case in manifest["cases"]],
                ["text_pdf"] * 5 + ["scanned_pdf"] * 5 + ["image"] * 5 + ["edge"] * 5,
            )
            self.assertEqual(
                sum(case["expected_status"] != "failure" for case in manifest["cases"]),
                19,
            )
            for case in manifest["cases"]:
                path = output / "generated" / case["source"]
                self.assertTrue(path.is_file(), case["source"])
                self.assertGreater(path.stat().st_size, 0)
                self.assertEqual(len(case["sha256"]), 64)
                if case["source"].endswith((".jpg", ".png")):
                    with Image.open(path) as image:
                        image.verify()
                elif case["expected_status"] != "failure":
                    self.assertGreaterEqual(len(PdfReader(str(path)).pages), 1)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run the test and verify RED**

Run:

```bash
python3 -m unittest tests/test_fixture_generator.py -v
```

Expected: FAIL because `tools/generate_fixtures.py` does not exist.

- [ ] **Step 4: Implement the deterministic fixture generator**

Create `tools/generate_fixtures.py`:

```python
#!/usr/bin/env python3
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas


CHINESE_FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
CASES = []


def add(identifier, category, suffix, date, merchant, amount, expected_status="archive", variant="normal"):
    CASES.append(
        {
            "id": identifier,
            "category": category,
            "source": f"{identifier}.{suffix}",
            "date": date,
            "merchant": merchant,
            "amount": f"{Decimal(amount):.2f}" if amount is not None else None,
            "currency": "CNY",
            "expected_status": expected_status,
            "variant": variant,
        }
    )


for index in range(1, 6):
    add(f"{index:02d}-text-pdf", "text_pdf", "pdf", f"2026-08-{index:02d}", f"青禾商店{index}", str(20 + index))
for index in range(6, 11):
    add(f"{index:02d}-scanned-pdf", "scanned_pdf", "pdf", f"2026-08-{index:02d}", f"云朵餐厅{index}", str(40 + index))
for index in range(11, 16):
    suffix = "jpg" if index % 2 else "png"
    add(f"{index:02d}-image", "image", suffix, f"2026-08-{index:02d}", f"山茶便利{index}", str(60 + index))
add("16-low-quality-missing-merchant", "edge", "jpg", "2026-07-16", "南风书店", "88.00", "manual", "missing_merchant")
add("17-illegal-and-formula-merchant", "edge", "png", "2026-07-17", "=A/B:C*D?", "99.00", "archive", "illegal_merchant")
add("18-duplicate-a", "edge", "png", "2026-07-18", "微光咖啡", "36.00", "archive", "duplicate")
add("19-duplicate-b", "edge", "png", "2026-07-18", "微光咖啡", "36.00", "archive", "duplicate")
add("20-corrupt", "edge", "pdf", None, None, None, "failure", "corrupt")


def font(size):
    return ImageFont.truetype(CHINESE_FONT, size=size, index=0)


def draw_receipt(case, low_quality=False):
    image = Image.new("RGB", (1240, 1754), "#fffdf8")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((90, 90, 1150, 1664), radius=42, outline="#466d63", width=5)
    draw.text((150, 160), "电子票据测试样本", fill="#234039", font=font(54))
    draw.text((150, 310), f"日期：{case['date']}", fill="#26332f", font=font(38))
    if case["variant"] != "missing_merchant":
        draw.text((150, 405), f"商家：{case['merchant']}", fill="#26332f", font=font(38))
    draw.text((150, 500), f"金额：¥ {case['amount']}", fill="#26332f", font=font(38))
    draw.text((150, 1510), f"样本编号：{case['id']}", fill="#6d7773", font=font(25))
    if low_quality:
        image = image.resize((496, 702)).resize((1240, 1754))
        image = ImageEnhance.Contrast(image).enhance(0.72)
    return image


def write_text_pdf(case, path):
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    document = canvas.Canvas(str(path), pagesize=(595, 842))
    document.setFont("STSong-Light", 22)
    document.drawString(72, 760, "电子票据测试样本")
    document.setFont("STSong-Light", 14)
    document.drawString(72, 690, f"日期：{case['date']}")
    document.drawString(72, 650, f"商家：{case['merchant']}")
    document.drawString(72, 610, f"金额：人民币 {case['amount']} 元")
    document.drawString(72, 90, f"样本编号：{case['id']}")
    document.save()


def generate(output):
    generated = output / "generated"
    generated.mkdir(parents=True, exist_ok=True)
    manifest_cases = []
    for case in CASES:
        destination = generated / case["source"]
        if case["variant"] == "corrupt":
            destination.write_bytes(b"%PDF-1.7\nCORRUPT-FIXTURE\n")
        elif case["category"] == "text_pdf":
            write_text_pdf(case, destination)
        else:
            image = draw_receipt(case, low_quality=case["variant"] == "missing_merchant")
            if destination.suffix == ".pdf":
                image.save(destination, "PDF", resolution=144.0)
            elif destination.suffix == ".jpg":
                image.save(destination, "JPEG", quality=58 if case["variant"] == "missing_merchant" else 88)
            else:
                image.save(destination, "PNG")
        emitted = dict(case)
        emitted["csv_merchant"] = ("'" + case["merchant"]) if case["merchant"] and case["merchant"][0] in "=+-@" else case["merchant"]
        emitted["sha256"] = hashlib.sha256(destination.read_bytes()).hexdigest()
        manifest_cases.append(emitted)
    payload = {"schema_version": 1, "cases": manifest_cases}
    (output / "manifest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("fixtures"))
    args = parser.parse_args()
    generate(args.output)


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Generate committed fixtures and verify GREEN**

Run:

```bash
python3 tools/generate_fixtures.py --output fixtures
python3 -m unittest tests/test_fixture_generator.py -v
```

Expected: one test passes; `fixtures/manifest.json` contains 20 cases and `fixtures/generated/` contains 20 files.

- [ ] **Step 6: Commit the fixture contract**

```bash
git add .gitignore requirements-dev.txt tests/test_fixture_generator.py tools/generate_fixtures.py fixtures
git commit -m "test: add synthetic invoice fixture contract"
```

## Task 2: Shortcut Capability Spike and Workflow Contracts

**Files:**
- Create: `tests/test_workflow_specs.py`
- Create: `tools/validate_workflow_specs.py`
- Create: `workflow-specs/invoice-pocket.json`
- Create: `workflow-specs/monthly-close.json`
- Create: `docs/workflows/action-capability-matrix.md`
- Create: `artifacts/dev/票夹-识别可行性.shortcut`

**Interfaces:**
- Consumes: representative fixture IDs `01-text-pdf`, `06-scanned-pdf`, and `11-image`.
- Produces: validated ordered action IDs and observed native-action capability decisions used to build both production workflows.

- [ ] **Step 1: Write the failing workflow-contract test**

Create `tests/test_workflow_specs.py`:

```python
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {"get_contents_of_url", "open_url", "send_message", "upload_file"}


class WorkflowContractTests(unittest.TestCase):
    def load(self, name):
        return json.loads((ROOT / "workflow-specs" / name).read_text(encoding="utf-8"))

    def test_invoice_pocket_contract(self):
        spec = self.load("invoice-pocket.json")
        self.assertEqual(spec["name"], "票夹")
        self.assertEqual(spec["production_root"], "iCloud Drive/Shortcuts/票夹")
        self.assertEqual(spec["accepted_extensions"], ["pdf", "jpg", "png"])
        ids = [action["id"] for action in spec["actions"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue({"resolve-input", "confirm-date", "confirm-merchant", "confirm-amount", "save-copy", "append-csv", "batch-summary"}.issubset(ids))
        self.assertFalse(FORBIDDEN.intersection(action["type"] for action in spec["actions"]))

    def test_monthly_close_contract(self):
        spec = self.load("monthly-close.json")
        self.assertEqual(spec["name"], "票夹月结")
        self.assertEqual(spec["production_root"], "iCloud Drive/Shortcuts/票夹")
        ids = [action["id"] for action in spec["actions"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue({"choose-year", "choose-month", "find-files", "make-zip", "share-zip"}.issubset(ids))
        self.assertFalse(FORBIDDEN.intersection(action["type"] for action in spec["actions"]))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the contract test and verify RED**

Run:

```bash
python3 -m unittest tests/test_workflow_specs.py -v
```

Expected: two errors because the JSON contracts do not exist.

- [ ] **Step 3: Build the native extraction capability spike**

In Apple Shortcuts on the Mac, create `票夹-识别可行性` with this exact logical sequence:

1. Accept files from the Share Sheet and Finder Quick Actions.
2. If no input exists, choose one file without multiple selection.
3. Read text from the input using the native text/content action shown by Shortcuts.
4. If no text is produced and the input can be converted to an image, extract text from the image.
5. Show the resulting text; if still empty, show `NO_TEXT`.

Run it with fixture IDs `01-text-pdf`, `06-scanned-pdf`, and `11-image`. Export the unsigned spike to `artifacts/dev/票夹-识别可行性.shortcut`.

Record one row per fixture in `docs/workflows/action-capability-matrix.md` with exact columns:

```markdown
| Fixture | Actual macOS action label | Result | Production decision |
|---|---|---|---|
```

Allowed production decisions are only `native-text`, `native-ocr`, or `manual-fallback`. If scanned PDF OCR is unavailable, choose `manual-fallback`; do not add a server or third-party OCR dependency.

- [ ] **Step 4: Create the exact workflow JSON contracts**

Create `workflow-specs/invoice-pocket.json` with this schema and ordered action contract:

```json
{
  "schema_version": 1,
  "name": "票夹",
  "accepted_extensions": ["pdf", "jpg", "png"],
  "production_root": "iCloud Drive/Shortcuts/票夹",
  "actions": [
    {"id": "resolve-input", "type": "resolve_input", "output": "input_files"},
    {"id": "filter-types", "type": "filter_extensions", "input": "input_files", "output": "supported_files"},
    {"id": "check-icloud", "type": "check_folder", "path": "iCloud Drive/Shortcuts/票夹"},
    {"id": "repeat-files", "type": "repeat_each", "input": "supported_files"},
    {"id": "extract-text", "type": "native_text_extraction", "input": "repeat_item", "fallback": "manual"},
    {"id": "propose-date", "type": "date_candidate", "input": "extracted_text", "pattern": "20\\d{2}[-/.年]\\d{1,2}[-/.月]\\d{1,2}日?", "output": "date_candidate"},
    {"id": "confirm-date", "type": "ask_date", "default": "date_candidate", "output": "confirmed_date"},
    {"id": "propose-merchant", "type": "merchant_candidate", "input": "extracted_text", "pattern": "商家[:：]\\s*([^\\r\\n]+)", "output": "merchant_candidate"},
    {"id": "confirm-merchant", "type": "ask_text", "default": "merchant_candidate", "output": "confirmed_merchant"},
    {"id": "propose-amount", "type": "amount_candidate", "currency": "CNY", "input": "extracted_text", "pattern": "(?:金额|合计|价税合计)[:：]?\\s*(?:¥|￥|人民币)?\\s*(\\d+(?:\\.\\d{1,2})?)", "output": "amount_candidate"},
    {"id": "confirm-amount", "type": "ask_number", "default": "amount_candidate", "output": "confirmed_amount"},
    {"id": "sanitize-merchant", "type": "replace_illegal_filename_characters", "replacement": "-", "output": "safe_merchant"},
    {"id": "format-filename", "type": "format_filename", "template": "YYYY-MM-DD_商家_金额.ext", "output": "archive_name"},
    {"id": "deduplicate-name", "type": "append_numeric_suffix", "start": 2, "output": "unique_archive_name"},
    {"id": "save-copy", "type": "save_copy", "overwrite": false, "output": "saved_file"},
    {"id": "escape-csv", "type": "escape_csv", "formula_prefixes": ["=", "+", "-", "@"], "formula_escape": "'", "output": "csv_row"},
    {"id": "append-csv", "type": "append_monthly_csv", "headers": ["日期", "商家", "金额", "原文件名", "归档文件名", "归档时间"]},
    {"id": "record-result", "type": "record_item_result", "values": ["success", "skipped", "failed"]},
    {"id": "batch-summary", "type": "show_batch_summary", "actions": ["open_archive", "done"]}
  ]
}
```

Create `workflow-specs/monthly-close.json`:

```json
{
  "schema_version": 1,
  "name": "票夹月结",
  "production_root": "iCloud Drive/Shortcuts/票夹",
  "actions": [
    {"id": "choose-year", "type": "choose_year", "output": "year"},
    {"id": "choose-month", "type": "choose_month", "output": "month"},
    {"id": "resolve-folder", "type": "resolve_month_folder", "template": "YYYY/MM", "output": "month_folder"},
    {"id": "find-files", "type": "find_files", "input": "month_folder", "exclude_extensions": ["zip"], "output": "month_files"},
    {"id": "guard-empty", "type": "stop_if_empty", "message": "没有找到这个月份的票据"},
    {"id": "make-zip", "type": "make_archive", "name_template": "票夹_YYYY-MM.zip", "output": "month_zip"},
    {"id": "show-count", "type": "show_file_count", "input": "month_files"},
    {"id": "share-zip", "type": "share_sheet", "input": "month_zip"}
  ]
}
```

Create `tools/validate_workflow_specs.py`:

```python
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
```

- [ ] **Step 5: Run workflow validation and verify GREEN**

Run:

```bash
python3 -m unittest tests/test_workflow_specs.py -v
python3 tools/validate_workflow_specs.py workflow-specs/invoice-pocket.json workflow-specs/monthly-close.json
```

Expected: two tests pass and both JSON files print `PASS`.

- [ ] **Step 6: Commit the capability evidence and contracts**

```bash
git add artifacts/dev/票夹-识别可行性.shortcut docs/workflows workflow-specs tests/test_workflow_specs.py tools/validate_workflow_specs.py
git commit -m "docs: lock shortcut workflow contracts"
```

## Task 3: Build and Validate the “票夹” Development Shortcut

**Files:**
- Create: `tests/test_archive_validator.py`
- Create: `tools/validate_archive.py`
- Create: `artifacts/dev/票夹-dev.shortcut`
- Create: `docs/workflows/票夹-build-record.md`
- Create: `docs/testing/macos-票夹-results.md`

**Interfaces:**
- Consumes: `workflow-specs/invoice-pocket.json` and all 20 manifest cases in order.
- Produces: an unsigned development shortcut targeting `work/archive`, plus machine-checked archive/CSV results for 19 processable cases.

- [ ] **Step 1: Write the failing archive-validator unit test**

Create `tests/test_archive_validator.py`:

```python
import csv
import json
import tempfile
import unittest
from pathlib import Path

from tools.validate_archive import build_expected, validate_archive


class ArchiveValidatorTests(unittest.TestCase):
    def test_accepts_matching_file_and_csv(self):
        manifest = {
            "cases": [
                {"id": "a", "source": "a.pdf", "date": "2026-08-10", "merchant": "A/B", "amount": "12.00", "expected_status": "archive"},
                {"id": "b", "source": "b.pdf", "date": "2026-08-10", "merchant": "A/B", "amount": "12.00", "expected_status": "archive"}
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = build_expected(manifest)
            month = root / "2026" / "08"
            month.mkdir(parents=True)
            rows = []
            for item in expected:
                (root / item["relative_path"]).write_bytes(b"fixture")
                rows.append([item["date"], item["merchant"], item["amount"], item["source"], item["archive_name"], "2026-08-10T12:00:00+08:00"])
            with (month / "票夹清单_2026-08.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["日期", "商家", "金额", "原文件名", "归档文件名", "归档时间"])
                writer.writerows(rows)
            self.assertEqual(validate_archive(root, manifest), [])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the validator test and verify RED**

Run:

```bash
python3 -m unittest tests/test_archive_validator.py -v
```

Expected: ERROR because `tools.validate_archive` does not exist.

- [ ] **Step 3: Implement the archive validator**

Create `tools/validate_archive.py`:

```python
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
```

- [ ] **Step 4: Run the validator test and verify GREEN**

Run:

```bash
python3 -m unittest tests/test_archive_validator.py -v
```

Expected: one test passes.

- [ ] **Step 5: Verify RED against an empty integration archive**

Create only the ignored test root, then run validation:

```bash
mkdir -p work/archive
python3 tools/validate_archive.py --archive work/archive --manifest fixtures/manifest.json
```

Expected: FAIL with missing file and missing CSV messages.

- [ ] **Step 6: Build `票夹-dev` in Apple Shortcuts**

Create a shortcut named `票夹-dev` using the ordered contract in `workflow-specs/invoice-pocket.json`. Set the development archive root to the absolute `work/archive` directory in the isolated worktree. Implement these exact observable behaviors:

1. Accept multiple PDF/JPG/PNG inputs from Share Sheet or file selection.
2. Process inputs in selection order.
3. Use only the native extraction decision recorded in `action-capability-matrix.md`.
4. Extract the date candidate with `20\\d{2}[-/.年]\\d{1,2}[-/.月]\\d{1,2}日?`, the merchant candidate with `商家[:：]\\s*([^\\r\\n]+)`, and the amount candidate with `(?:金额|合计|价税合计)[:：]?\\s*(?:¥|￥|人民币)?\\s*(\\d+(?:\\.\\d{1,2})?)`.
5. Ask for date, merchant, and amount for every processable item, prefilled when a candidate exists.
6. Normalize the confirmed date to `YYYY-MM-DD`, format the CNY amount with two decimals, and reject invalid date/amount without writing a file.
7. Replace `\\ / : * ? " < > |` in the filename merchant segment with `-`.
8. Add `_02`, `_03`, and later suffixes before the extension when needed.
9. Copy the original bytes to `YYYY/MM`; never overwrite or delete input.
10. Create the monthly CSV with exact headers, quote CSV fields, and prefix merchant values beginning `=`, `+`, `-`, or `@` with a single apostrophe before writing.
11. If CSV writing fails after file copy, retry CSV only; do not copy the file again.
12. Show success/skipped/failed counts at the end.

Record every actual macOS Shortcuts action label and its contract action ID in `docs/workflows/票夹-build-record.md`. Export the unsigned development shortcut to `artifacts/dev/票夹-dev.shortcut`.

- [ ] **Step 7: Run the full Mac fixture matrix and verify GREEN**

Run the shortcut with the generated fixtures in manifest order. For case 16, manually enter merchant `南风书店`; for case 20, confirm it reports failure and creates no output.

Then run:

```bash
python3 tools/validate_archive.py --archive work/archive --manifest fixtures/manifest.json
```

Expected: `PASS archive matches 19 processable fixtures`.

Write `docs/testing/macos-票夹-results.md` with the tested macOS version, Shortcuts version if visible, date/time, 20 case results, validator output, and a statement that the inputs’ SHA-256 values still match `fixtures/manifest.json`.

- [ ] **Step 8: Commit the validated development shortcut**

```bash
git add artifacts/dev/票夹-dev.shortcut docs/workflows/票夹-build-record.md docs/testing/macos-票夹-results.md tests/test_archive_validator.py tools/validate_archive.py
git commit -m "feat: build and validate invoice filing shortcut"
```

## Task 4: Build and Validate “票夹月结”

**Files:**
- Create: `tests/test_monthly_zip_validator.py`
- Create: `tools/validate_monthly_zip.py`
- Create: `artifacts/dev/票夹月结-dev.shortcut`
- Create: `docs/workflows/票夹月结-build-record.md`
- Create: `docs/testing/macos-票夹月结-results.md`

**Interfaces:**
- Consumes: the validated `work/archive` output from Task 3.
- Produces: one ZIP per requested non-empty month whose members exactly equal that month’s archived tickets plus CSV.

- [ ] **Step 1: Write the failing ZIP-validator test**

Create `tests/test_monthly_zip_validator.py`:

```python
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.validate_monthly_zip import validate_zip


class MonthlyZipValidatorTests(unittest.TestCase):
    def test_accepts_exact_month_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            month = root / "2026" / "08"
            month.mkdir(parents=True)
            (month / "a.pdf").write_bytes(b"pdf")
            (month / "票夹清单_2026-08.csv").write_text("日期\n", encoding="utf-8")
            archive = root / "票夹_2026-08.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                handle.write(month / "a.pdf", "a.pdf")
                handle.write(month / "票夹清单_2026-08.csv", "票夹清单_2026-08.csv")
            self.assertEqual(validate_zip(archive, month), [])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test and verify RED**

Run:

```bash
python3 -m unittest tests/test_monthly_zip_validator.py -v
```

Expected: ERROR because `tools.validate_monthly_zip` does not exist.

- [ ] **Step 3: Implement ZIP validation**

Create `tools/validate_monthly_zip.py`:

```python
#!/usr/bin/env python3
import argparse
import zipfile
from pathlib import Path


def validate_zip(archive, month_folder):
    expected = sorted(path.name for path in month_folder.iterdir() if path.is_file() and path.suffix.lower() != ".zip")
    errors = []
    try:
        with zipfile.ZipFile(archive) as handle:
            bad = handle.testzip()
            if bad:
                errors.append(f"corrupt member: {bad}")
            actual = sorted(Path(name).name for name in handle.namelist() if not name.endswith("/"))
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
```

- [ ] **Step 4: Run the test and verify GREEN**

Run:

```bash
python3 -m unittest tests/test_monthly_zip_validator.py -v
```

Expected: one test passes.

- [ ] **Step 5: Build and export `票夹月结-dev`**

Create `票夹月结-dev` from `workflow-specs/monthly-close.json`, targeting the Task 3 `work/archive` root. Verify both populated months (`2026/07`, `2026/08`) and one empty month. The empty month must show `没有找到这个月份的票据` and must not create a ZIP.

Record actual action labels in `docs/workflows/票夹月结-build-record.md`. Export the unsigned shortcut to `artifacts/dev/票夹月结-dev.shortcut`.

- [ ] **Step 6: Validate July and August ZIPs**

Run:

```bash
python3 tools/validate_monthly_zip.py --zip work/票夹_2026-07.zip --month-folder work/archive/2026/07
python3 tools/validate_monthly_zip.py --zip work/票夹_2026-08.zip --month-folder work/archive/2026/08
```

Expected: both commands print `PASS monthly ZIP matches archive folder`.

Record the two PASS results and empty-month behavior in `docs/testing/macos-票夹月结-results.md`.

- [ ] **Step 7: Commit the month-close workflow**

```bash
git add artifacts/dev/票夹月结-dev.shortcut docs/workflows/票夹月结-build-record.md docs/testing/macos-票夹月结-results.md tests/test_monthly_zip_validator.py tools/validate_monthly_zip.py
git commit -m "feat: add validated monthly archive shortcut"
```

## Task 5: User Documentation and Release Tooling

**Files:**
- Create: `README.md`
- Create: `PRIVACY.md`
- Create: `KNOWN_LIMITATIONS.md`
- Create: `CHANGELOG.md`
- Create: `docs/INSTALL.md`
- Create: `tests/test_documentation_contract.py`
- Create: `tests/test_release_builder.py`
- Create: `tools/build_release.py`

**Interfaces:**
- Consumes: two production-name unsigned `.shortcut` exports in `artifacts/unsigned/`.
- Produces: user-facing disclosures and a deterministic manifest/checksum/ZIP builder used after signing and iPhone verification.

- [ ] **Step 1: Write failing documentation-contract tests**

Create `tests/test_documentation_contract.py`:

```python
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DocumentationContractTests(unittest.TestCase):
    def test_privacy_discloses_icloud_and_no_developer_collection(self):
        text = (ROOT / "PRIVACY.md").read_text(encoding="utf-8")
        for required in ["iCloud Drive", "Apple", "不会发送给开发者", "第三方识别服务"]:
            self.assertIn(required, text)
        for forbidden in ["绝不离开设备", "绝不上传", "100%安全"]:
            self.assertNotIn(forbidden, text)

    def test_limitations_name_exact_supported_environment(self):
        text = (ROOT / "KNOWN_LIMITATIONS.md").read_text(encoding="utf-8")
        for required in ["iPhone 17 Pro", "iOS 26.4.1", "PDF", "JPG", "PNG", "不验真", "不报税"]:
            self.assertIn(required, text)


if __name__ == "__main__":
    unittest.main()
```

Create `tests/test_release_builder.py`:

```python
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.build_release import build_release


class ReleaseBuilderTests(unittest.TestCase):
    def test_builds_manifest_checksums_and_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            signed = root / "signed"
            signed.mkdir()
            (signed / "票夹.shortcut").write_bytes(b"signed-main")
            (signed / "票夹月结.shortcut").write_bytes(b"signed-close")
            docs = root / "docs"
            docs.mkdir()
            for name in ["README.md", "PRIVACY.md", "KNOWN_LIMITATIONS.md", "INSTALL.md"]:
                (docs / name).write_text(name, encoding="utf-8")
            output = root / "release"
            build_release("1.0.0", signed, docs, output)
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["version"], "1.0.0")
            self.assertEqual(len(manifest["files"]), 6)
            self.assertTrue((output / "SHA256SUMS").is_file())
            with zipfile.ZipFile(output / "票夹-v1.0.0.zip") as archive:
                self.assertEqual(len(archive.namelist()), 6)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests and verify RED**

Run:

```bash
python3 -m unittest tests/test_documentation_contract.py tests/test_release_builder.py -v
```

Expected: errors because the documentation and release builder do not exist.

- [ ] **Step 3: Write the user documentation**

Create these files with the exact responsibilities below:

- `README.md`: product purpose, two included shortcuts, supported formats, installation link to `docs/INSTALL.md`, privacy link, compatibility statement, and “not Apple-sponsored” disclaimer.
- `PRIVACY.md`: state that extraction happens on-device; files are saved only to the user’s iCloud Drive; Apple may sync them under the user’s settings; nothing is sent to the developer or a third-party recognition service; no analytics or account exists.
- `KNOWN_LIMITATIONS.md`: state that only iPhone 17 Pro/iOS 26.4.1 is verified; only PDF/JPG/PNG are supported; damaged/password-protected files may fail; scanned text may require manual entry; one file is treated as one ticket; CNY only; the tool does not verify invoices, file taxes, or provide financial advice.
- `CHANGELOG.md`: add `1.0.0 - 2026-08-10` with the two workflows and exact supported formats.
- `docs/INSTALL.md`: install both signed shortcuts, enable iCloud Drive, run once to grant selected-file and folder access, and explain how to remove the shortcuts without deleting archived files.

Use the brand line `票据收好，需要时轻松找到。` Do not use `一秒找到`, `绝不上传`, `百分百识别`, or `Apple 官方`.

- [ ] **Step 4: Implement deterministic release building**

Create `tools/build_release.py`:

```python
#!/usr/bin/env python3
import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path


SHORTCUTS = ["票夹.shortcut", "票夹月结.shortcut"]
DOCUMENTS = ["README.md", "PRIVACY.md", "KNOWN_LIMITATIONS.md", "INSTALL.md"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_release(version, signed_dir, docs_dir, output):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"release output must be empty: {output}")
    output.mkdir(parents=True, exist_ok=True)
    sources = [(signed_dir / name, name) for name in SHORTCUTS]
    sources += [(docs_dir / name, name) for name in DOCUMENTS]
    for source, _ in sources:
        if not source.is_file() or source.stat().st_size == 0:
            raise FileNotFoundError(source)
    emitted = []
    for source, name in sources:
        destination = output / name
        shutil.copyfile(source, destination)
        emitted.append({"name": name, "sha256": digest(destination), "bytes": destination.stat().st_size})
    manifest = {
        "schema_version": 1,
        "version": version,
        "verified_device": "iPhone 17 Pro",
        "verified_os": "iOS 26.4.1",
        "files": emitted,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "SHA256SUMS").write_text("".join(f"{item['sha256']}  {item['name']}\n" for item in emitted), encoding="utf-8")
    archive_path = output / f"票夹-v{version}.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for _, name in sources:
            archive.write(output / name, name)
    return archive_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--signed-dir", type=Path, required=True)
    parser.add_argument("--docs-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(build_release(args.version, args.signed_dir, args.docs_dir, args.output))


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run documentation and release tests GREEN**

Run:

```bash
python3 -m unittest tests/test_documentation_contract.py tests/test_release_builder.py -v
```

Expected: all three tests pass.

- [ ] **Step 6: Create production-name unsigned exports**

Duplicate the two validated development shortcuts in Apple Shortcuts. Rename them exactly `票夹` and `票夹月结`. Change only the archive root from the isolated test directory to `iCloud Drive/Shortcuts/票夹`. Re-run one PDF, one JPG, one PNG, the duplicate-name case, and one July month close against a dedicated synthetic iCloud test folder before switching to the final production root.

Audit each production shortcut against its JSON contract and build record. Export unsigned files to:

```text
artifacts/unsigned/票夹.shortcut
artifacts/unsigned/票夹月结.shortcut
```

- [ ] **Step 7: Commit docs, tooling, and unsigned candidates**

```bash
git add README.md PRIVACY.md KNOWN_LIMITATIONS.md CHANGELOG.md docs/INSTALL.md artifacts/unsigned tests/test_documentation_contract.py tests/test_release_builder.py tools/build_release.py
git commit -m "docs: prepare Invoice Pocket release candidate"
```

## Task 6: Sign, Install, and Verify on iPhone 17 Pro

**Files:**
- Create: `releases/rc1/票夹.shortcut`
- Create: `releases/rc1/票夹月结.shortcut`
- Create: `docs/testing/ios-26.4.1-results.md`
- Create: `docs/testing/evidence/*`
- Create: `docs/release/v1.0.0.md`
- Create: `releases/v1.0.0/*`

**Interfaces:**
- Consumes: audited unsigned production exports and 20 synthetic fixtures.
- Produces: signed, device-verified v1.0.0 artifacts and exact acceptance evidence. Publication remains blocked until this task passes.

- [ ] **Step 1: Verify RED before signed artifacts exist**

Run:

```bash
test -s releases/rc1/票夹.shortcut
test -s releases/rc1/票夹月结.shortcut
```

Expected: both checks fail because release candidates have not been signed.

- [ ] **Step 2: Sign both release candidates with Apple’s official CLI**

Run only after confirming the Mac is signed into the intended Apple account and network access is approved:

```bash
mkdir -p releases/rc1
shortcuts sign --mode anyone --input artifacts/unsigned/票夹.shortcut --output releases/rc1/票夹.shortcut
shortcuts sign --mode anyone --input artifacts/unsigned/票夹月结.shortcut --output releases/rc1/票夹月结.shortcut
test -s releases/rc1/票夹.shortcut
test -s releases/rc1/票夹月结.shortcut
```

Expected: signing succeeds and both final checks exit 0. Apple receives a copy for validation as part of signing; do not embed real ticket data in either shortcut.

- [ ] **Step 3: Install both signed files on the verification device**

Transfer only the signed RC files to the user’s iPhone 17 Pro on iOS 26.4.1. Install both and capture non-sensitive screenshots of:

1. the import preview for each shortcut;
2. both installed shortcuts in the Shortcuts library;
3. `票夹` visible in the PDF/image Share Sheet;
4. the initial iCloud permission prompt or granted state.

Save screenshots under `docs/testing/evidence/` with no real ticket content.

- [ ] **Step 4: Run the complete iPhone acceptance matrix**

Copy the 20 generated fixtures to the phone. Process them in manifest order. Record one row per ID in `docs/testing/ios-26.4.1-results.md` with columns:

```markdown
| ID | Input route | Extraction | Confirmation | File result | CSV result | Original unchanged | Verdict |
|---|---|---|---|---|---|---|---|
```

Required outcomes:

- cases 01-19: archived with exact fields after confirmation;
- case 16: manual merchant entry works;
- case 17: `=A/B:C*D?` becomes `=A-B-C-D-` only in the archive filename, while CSV stores `'=A/B:C*D?` to prevent formula execution;
- cases 18-19: second archive name ends `_02` and neither file is overwritten;
- case 20: clear failure, no archive file, no CSV row;
- a canceled current item creates neither archive nor row and stops the remaining batch;
- a locally available iCloud test folder remains usable with networking disabled;
- July and August monthly ZIPs open and contain the expected files plus CSV.

- [ ] **Step 5: Re-run objective validators on synced test output**

After the iPhone output syncs back to the Mac, run:

```bash
python3 tools/validate_archive.py --archive work/ios-archive --manifest fixtures/manifest.json
python3 tools/validate_monthly_zip.py --zip work/ios-票夹_2026-07.zip --month-folder work/ios-archive/2026/07
python3 tools/validate_monthly_zip.py --zip work/ios-票夹_2026-08.zip --month-folder work/ios-archive/2026/08
```

Expected: all three commands print PASS. If any fails, fix the workflow, replace only the two disposable files under `releases/rc1/`, re-sign them, and repeat the entire iPhone matrix; do not test only the failed case.

- [ ] **Step 6: Back up and recoverably remove synthetic iCloud acceptance output**

Copy the exact synthetic `2026/07` and `2026/08` output folders to `work/ios-acceptance-backup`, re-run the archive validator against the backup, and confirm its hashes/evidence are recorded. Show the user the two exact iCloud month folders. After approval, move only those two synthetic folders to Trash using Finder; do not use `rm`, a wildcard, an unresolved variable, or a recursive command against the `票夹` root. Confirm the production root contains no synthetic CSV or ticket before customer use. The Trash copy remains recoverable.

- [ ] **Step 7: Build and verify the final v1.0.0 bundle**

Copy the passing RC shortcuts to a temporary signed input directory and assemble docs:

```bash
mkdir -p work/signed-v1 work/release-docs
cp releases/rc1/票夹.shortcut work/signed-v1/票夹.shortcut
cp releases/rc1/票夹月结.shortcut work/signed-v1/票夹月结.shortcut
cp README.md PRIVACY.md KNOWN_LIMITATIONS.md work/release-docs/
cp docs/INSTALL.md work/release-docs/INSTALL.md
python3 tools/build_release.py --version 1.0.0 --signed-dir work/signed-v1 --docs-dir work/release-docs --output releases/v1.0.0
cd releases/v1.0.0
shasum -a 256 -c SHA256SUMS
python3 -m zipfile -t 票夹-v1.0.0.zip
cd ../..
```

Expected: every checksum reports `OK`; ZIP test reports `Done testing`.

Write `docs/release/v1.0.0.md` with commit SHA, device/OS, signed-file hashes, test commands, results, and known limitations.

- [ ] **Step 8: Commit and tag the verified release**

```bash
git add releases/v1.0.0 docs/testing docs/release/v1.0.0.md
git commit -m "release: verify Invoice Pocket v1.0.0"
git tag -a v1.0.0 -m "Invoice Pocket v1.0.0"
```

## Task 7: Storefront and Scenario Marketing Assets

**Files:**
- Create: `tests/test_marketing_contract.py`
- Create: `marketing/index.html`
- Create: `marketing/listing.md`
- Create: `marketing/content/01-work-expense.md`
- Create: `marketing/content/02-personal-archive.md`
- Create: `marketing/content/03-warranty-records.md`
- Create: `marketing/assets/*`

**Interfaces:**
- Consumes: verified v1.0.0 screenshots and synthetic fixtures only.
- Produces: one broad-position storefront and three narrow scenario campaigns, all pointing to the same RMB 29.9 package.

- [ ] **Step 1: Write the failing marketing-copy contract test**

Create `tests/test_marketing_contract.py`:

```python
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FILES = [
    ROOT / "marketing/listing.md",
    ROOT / "marketing/content/01-work-expense.md",
    ROOT / "marketing/content/02-personal-archive.md",
    ROOT / "marketing/content/03-warranty-records.md",
]


class MarketingContractTests(unittest.TestCase):
    def test_copy_is_broad_positioned_and_truthful(self):
        combined = "\n".join(path.read_text(encoding="utf-8") for path in FILES)
        for required in ["票据收好，需要时轻松找到", "29.9", "PDF", "JPG", "PNG", "iOS 26.4.1", "iCloud Drive"]:
            self.assertIn(required, combined)
        for forbidden in ["一秒找到", "绝不上传", "百分百识别", "Apple 官方", "保证赚钱"]:
            self.assertNotIn(forbidden, combined)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test and verify RED**

Run:

```bash
python3 -m unittest tests/test_marketing_contract.py -v
```

Expected: ERROR because marketing files do not exist.

- [ ] **Step 3: Build the responsive visual reference page**

Create `marketing/index.html` as a dependency-free responsive HTML page using these exact design tokens:

```css
:root {
  --sage-700: #2d6759;
  --sage-100: #d7e8e0;
  --mist: #edf5f1;
  --paper: #fcfffd;
  --warm-gray: #6d7773;
  --clay: #ead8d2;
  --lilac: #dfdbef;
  --ink: #213c35;
}
```

The page must contain: brand line, three-step workflow, supported formats, privacy disclosure, verified-device statement, exact limitations, RMB 29.9 price, package contents, and installation CTA. Use system fonts and semantic HTML; do not load analytics, remote fonts, images, or scripts.

- [ ] **Step 4: Write the exact listing and three content angles**

`marketing/listing.md` must use the broad product headline and explicitly say:

```text
票据收好，需要时轻松找到。
自动命名、按月归档、生成清单。报销、对账、售后，需要时都能找到。
```

Then include price, included files, verified environment, PDF/JPG/PNG support, iCloud disclosure, manual-confirmation behavior, and limitations.

Each scenario file must contain one 20-35 second demonstration script, one cover headline, one caption, and one CTA:

- `01-work-expense.md`: scattered WeChat/mail tickets to a monthly expense folder;
- `02-personal-archive.md`: freelance/project expenses and CSV list;
- `03-warranty-records.md`: retaining purchase invoices for later service.

All screenshots must use generated fixtures. Save assets under `marketing/assets/`.

- [ ] **Step 5: Verify marketing GREEN and inspect in a real browser**

Run:

```bash
python3 -m unittest tests/test_marketing_contract.py -v
python3 -m http.server 8765 --directory marketing
```

Expected: test passes. Run the server in a managed PTY session, inspect `http://localhost:8765/` in a real browser at 390 px and 1440 px widths, then stop the server with Ctrl-C. Verify no horizontal overflow, all disclosures visible, CTA readable, and contrast sufficient without relying only on color.

- [ ] **Step 6: Commit launch assets**

```bash
git add marketing tests/test_marketing_contract.py
git commit -m "feat: add Invoice Pocket launch assets"
```

## Task 8: Publish the Product and Start the Commercial Oracle

**Files:**
- Create: `docs/metrics/launch.csv`
- Modify: `docs/release/v1.0.0.md`
- Modify: `marketing/listing.md` only if the live platform imposes a verified formatting limit.

**Interfaces:**
- Consumes: `releases/v1.0.0/票夹-v1.0.0.zip` and approved marketing assets.
- Produces: a live RMB 29.9 storefront URL and the initial metric baseline. External account and payment actions require user authentication/approval.

- [ ] **Step 1: Re-verify the live sales-channel rules**

Open the official 面包多 creator help and current terms. Record the verification date, supported software/digital-download delivery method, service fee, identity requirements, payout requirements, refund mechanism, and file-size limit in `docs/release/v1.0.0.md`. If direct software delivery is no longer permitted, stop publication and report `CHANNEL_BLOCKED`; do not silently switch to an unapproved marketplace.

- [ ] **Step 2: User completes identity and payout gates**

The user signs into the creator account, completes required real-name/entity verification, and binds the intended payout account. Never write credentials, identity numbers, payment tokens, cookies, or screenshots containing them into the repository or chat.

- [ ] **Step 3: Create a draft listing and request final external-action approval**

Create the listing from `marketing/listing.md`, set price to RMB 29.9, upload `releases/v1.0.0/票夹-v1.0.0.zip`, and attach approved synthetic screenshots. Before pressing the platform’s final publish button, show the user the exact title, price, description, delivery file, fee, and payout destination summary.

- [ ] **Step 4: Publish and verify the buyer path**

After explicit approval, publish the listing. Verify from a logged-out buyer view that the title, price, compatibility, privacy disclosure, limitations, and purchase CTA render correctly. Do not make a self-purchase or fabricate an order.

Save the public URL and publication timestamp in `docs/release/v1.0.0.md`.

- [ ] **Step 5: Publish approved scenario content**

For each authenticated content account supplied by the user, create a draft using the corresponding file under `marketing/content/`. Show the exact post preview before publication. Publish only after approval and preserve the live URL in the release document. Do not use fake comments, fake reviews, bulk unsolicited messages, or engagement manipulation.

- [ ] **Step 6: Start the commercial metric ledger**

Create `docs/metrics/launch.csv` with this header and first baseline row:

```csv
date,product_page_views,orders,gross_revenue_cny,refunds,source,notes
2026-08-10,0,0,0.00,0,baseline,listing published
```

Use `2026-08-10` only if publication occurs on that date; otherwise use the actual Asia/Shanghai publication date observed when the listing becomes public.

Evaluation rules:

- at 100 valid product-page views: continue only if orders are at least 3;
- at day 30: stop feature expansion if total orders are below 10;
- evaluate memberships, cloud licensing, or a native App only if day-30 orders reach 50.

- [ ] **Step 7: Commit publication evidence**

```bash
git add docs/release/v1.0.0.md docs/metrics/launch.csv
git commit -m "chore: record Invoice Pocket launch"
```

## Final Verification Before Claiming Completion

Run:

```bash
python3 -m unittest discover -s tests -v
python3 tools/validate_workflow_specs.py workflow-specs/invoice-pocket.json workflow-specs/monthly-close.json
git diff --check
git status --short
git log --oneline --decorate -10
```

Expected:

- all unit tests pass;
- both workflow specs print PASS;
- `git diff --check` emits no output;
- worktree is clean;
- `v1.0.0` tag points to the device-verified release commit;
- public listing URL is recorded only after a real logged-out verification;
- commercial success remains “not yet proven” until the view/order oracle is reached.
