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
                self.assertTrue(all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in archive.infolist()))


if __name__ == "__main__":
    unittest.main()
