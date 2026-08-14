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
