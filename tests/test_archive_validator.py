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

    def test_rejects_unescaped_comma_and_quote_in_csv_field(self):
        manifest = {
            "cases": [
                {
                    "id": "quoted-merchant",
                    "source": "quoted.pdf",
                    "date": "2028-09-01",
                    "merchant": 'A,"B"',
                    "amount": "21.00",
                    "expected_status": "archive",
                }
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            month = root / "2028" / "09"
            month.mkdir(parents=True)
            archive_name = "2028-09-01_A,-B-_21.00.pdf"
            (month / archive_name).write_bytes(b"fixture")
            (month / "票夹清单_2028-09.csv").write_text(
                "日期,商家,金额,原文件名,归档文件名,归档时间\n"
                f'2028-09-01,A,"B",21.00,quoted.pdf,{archive_name},2028-09-01T12:00:00+08:00',
                encoding="utf-8",
            )

            errors = validate_archive(root, manifest)

            self.assertTrue(errors)

            with (month / "票夹清单_2028-09.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["日期", "商家", "金额", "原文件名", "归档文件名", "归档时间"])
                writer.writerow(["2028-09-01", 'A,"B"', "21.00", "quoted.pdf", archive_name, "2028-09-01T12:00:00+08:00"])

            self.assertEqual(validate_archive(root, manifest), [])


if __name__ == "__main__":
    unittest.main()
