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

    def test_accepts_macos_zip_with_unset_utf8_filename_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            month = root / "2026" / "08"
            month.mkdir(parents=True)
            filename = "票夹清单_2026-08.csv"
            (month / filename).write_text("日期\n", encoding="utf-8")
            archive = root / "票夹_2026-08.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                handle.write(month / filename, filename)

            data = bytearray(archive.read_bytes())
            for signature, flag_offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
                start = 0
                while (index := data.find(signature, start)) != -1:
                    flags = int.from_bytes(data[index + flag_offset:index + flag_offset + 2], "little")
                    data[index + flag_offset:index + flag_offset + 2] = (flags & ~0x800).to_bytes(2, "little")
                    start = index + 4
            archive.write_bytes(data)

            self.assertEqual(validate_zip(archive, month), [])


if __name__ == "__main__":
    unittest.main()
