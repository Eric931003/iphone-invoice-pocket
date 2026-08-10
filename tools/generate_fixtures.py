#!/usr/bin/env python3
import argparse
import hashlib
import json
import time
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
    document = canvas.Canvas(str(path), pagesize=(595, 842), invariant=1)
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
                image.save(
                    destination,
                    "PDF",
                    resolution=144.0,
                    creationDate=time.gmtime(0),
                    modDate=time.gmtime(0),
                )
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
