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
