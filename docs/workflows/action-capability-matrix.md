# Native Action Capability Matrix

| Fixture | Actual macOS action label | Result | Production decision |
|---|---|---|---|
| `01-text-pdf` | `从PDF中获取文本` | Extracted the full synthetic date, merchant, amount, and fixture ID; exit 0 | native-text |
| `06-scanned-pdf` | `从PDF中获取文本`; `从输入中获取图像`; `从图像中提取文本` | Completed with empty output; exit 0 | manual-fallback |
| `11-image` | `从PDF中获取文本`; `从输入中获取图像`; `从图像中提取文本` | No result after 120 seconds; run cancelled | manual-fallback |

All three fixtures are synthetic project fixtures. Runs used the native macOS `shortcuts run` command outside the repository sandbox because the sandbox cannot communicate with the Shortcuts helper. The two `manual-fallback` entries are conservative production decisions: scanned-PDF OCR returned no usable text and the image path did not complete within the bounded test window. No server or third-party OCR dependency is proposed.
