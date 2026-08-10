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
