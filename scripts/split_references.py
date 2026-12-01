#!/usr/bin/env python3
"""Crop the user's original 15-style sheet without repainting or resampling."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "assets" / "references"

# Boxes are deliberately per-item: a uniform 5-column grid would cut the left
# arm off cursor 05's crosshair. Keep every gesture mark and original caption.
ITEMS = [
    ("normal", "正常选择", (20, 120, 258, 335), "斜身扑抱箭头，右后腿翘起；右前蹄和抬起后蹄外侧各一笔动态弧线。"),
    ("help", "帮助选择", (275, 110, 493, 335), "小猪坐姿，左上方箭头与问号；保持原图的好奇表情。"),
    ("working", "后台运行", (512, 128, 768, 335), "小猪向前趴跑，左上箭头、后方圆点等待环和短线。"),
    ("busy", "忙碌", (780, 120, 995, 335), "小猪翻转眩晕，旋涡眼，外围分段蓝色圆环与动作短线。"),
    ("precision", "精确选择", (1006, 125, 1270, 335), "小猪趴低眯眼，左上方蓝色准星及黄色短笔画。"),
    ("text", "文本选择", (32, 345, 245, 552), "小猪躲在蓝色 I 形光标右侧，前蹄抱住竖杆。"),
    ("handwriting", "手写", (275, 350, 495, 552), "小猪抱着蓝色笔书写，保留用力表情、笔尖和下方笔迹。"),
    ("unavailable", "不可用", (548, 350, 768, 552), "小猪低头、闭眼、出汗，旁边红色禁止标记；仔细检查两只耳朵，不能增加第三片。"),
    ("resize-vertical", "垂直调整", (798, 337, 995, 552), "小猪竖直抱住上下双向箭头，两侧短弧线体现动作。"),
    ("resize-horizontal", "水平调整", (1006, 350, 1270, 552), "小猪趴在左右双向箭头上睡觉，前蹄搭在箭杆上，上方有小气泡。"),
    ("resize-nwse", "对角调整 1", (32, 564, 255, 809), "左上／右下双向箭头，身体倾斜；保留原图闭眼表情和动作弧线。"),
    ("resize-nesw", "对角调整 2", (275, 564, 495, 809), "右上／左下双向箭头，小猪用力抱住，保留眯眼和蓝色汗滴。"),
    ("move", "移动", (512, 564, 788, 809), "四向箭头在左、小猪在右；参考原图站姿和两者比例。"),
    ("alternate", "候选选择", (800, 564, 997, 809), "小猪坐姿，上方竖直向上箭头，旁边黄色短笔画。"),
    ("link", "链接选择", (1006, 580, 1270, 809), "手形在左、小猪在右，保留眨眼／笑眼和指尖旁黄色短笔画。"),
]


def main() -> None:
    source = DEST / "original-overview.jpg"
    with Image.open(source) as loaded:
        image = loaded.convert("RGB")
    if image.size != (1280, 853):
        raise ValueError("Crop coordinates are defined for the original 1280 x 853 sheet")
    manifest = {
        "source": source.name,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "source_size": list(image.size),
        "coordinate_format": "[left, top, right, bottom], right/bottom exclusive",
        "method": "pixel-preserving crop; no resize, redraw, background removal or enhancement",
        "references": [],
    }
    board = Image.new("RGB", (1500, 840), "#e9e7e3")
    draw = ImageDraw.Draw(board)
    for number, (role, title, box, note) in enumerate(ITEMS, 1):
        filename = f"{number:02d}-{role}.png"
        crop = image.crop(box)
        crop.save(DEST / filename, optimize=True)
        # A padded contact sheet is for navigation only. Each original crop is
        # kept at native resolution, including the original Chinese caption.
        col, row = (number - 1) % 5, (number - 1) // 5
        x, y = col * 300, row * 280
        draw.rectangle((x + 3, y + 3, x + 296, y + 276), fill="white")
        board.paste(crop, (x + (300 - crop.width) // 2, y + (280 - crop.height) // 2))
        manifest["references"].append({
            "number": number, "role": role, "title": title, "file": filename,
            "crop_box": list(box), "size": list(crop.size), "reference_notes": note,
        })
        print(f"{filename}: {crop.width} x {crop.height}")
    (DEST / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    board.save(DEST / "contact-sheet.png", optimize=True)
    with zipfile.ZipFile(DEST / "reference-crops.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for reference in manifest["references"]:
            archive.write(DEST / reference["file"], reference["file"])


if __name__ == "__main__":
    main()
