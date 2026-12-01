#!/usr/bin/env python3
"""Build static Mousecape themes without repainting approved source artwork."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import plistlib
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def load_artwork(config: dict) -> tuple[dict, dict]:
    """Pad rectangular sources and translate hotspots, preserving source pixels."""
    images, geometry = {}, {}
    for role, spec in config["cursors"].items():
        with Image.open(ASSETS / spec["source"]) as source:
            original = source.convert("RGBA")
        if original.getchannel("A").getextrema() != (0, 255):
            raise ValueError(f"{role}: expected actual transparency")
        x, y = spec["hotspot_pixels"]
        if not (0 <= x < original.width and 0 <= y < original.height):
            raise ValueError(f"{role}: hotspot outside source")
        if original.getpixel((x, y))[3] < 128:
            raise ValueError(f"{role}: hotspot in transparent pixels")
        side = max(original.size)
        offset = ((side - original.width) // 2, (side - original.height) // 2)
        square = Image.new("RGBA", (side, side))
        square.paste(original, offset)  # No mask: preserve every RGBA channel.
        images[role] = square
        geometry[role] = {
            "source_size": list(original.size), "canvas_size": side,
            "padding_offset": list(offset), "canvas_hotspot": [x + offset[0], y + offset[1]],
        }
    return images, geometry


def font(size: int) -> ImageFont.ImageFont:
    for candidate in [
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default(size=size)


def preview(images: dict, config: dict) -> Path:
    columns, cell_width, cell_height = 5, 320, 550
    rows = math.ceil(len(images) / columns)
    canvas = Image.new("RGB", (columns * cell_width, 125 + rows * cell_height), "#f3f4f6")
    draw = ImageDraw.Draw(canvas)
    mapped = sum(bool(spec["identifiers"]) for spec in config["cursors"].values())
    draw.text((24, 16), config["name"], font=font(32), fill="#24394b")
    draw.text((24, 64), f"{len(images)} 款静态素材 · {mapped} 种系统状态 · 32 / 48 / 64 pt", font=font(21), fill="#687585")
    for index, (role, source) in enumerate(images.items()):
        x = index % columns * cell_width + 12
        y = 125 + index // columns * cell_height
        spec = config["cursors"][role]
        draw.text((x + 8, y), f"{index + 1:02d}  {spec['label']}", font=font(20), fill="#24394b")
        for offset, height, background in [(34, 230, "#fffdf9"), (276, 174, "#263747")]:
            tile = Image.new("RGBA", (296, height), background)
            sample = source.copy()
            sample.thumbnail((280, height - 12), Image.Resampling.LANCZOS)
            tile.alpha_composite(sample, ((296 - sample.width) // 2, (height - sample.height) // 2))
            canvas.paste(tile.convert("RGB"), (x, y + offset))
        for position, points in enumerate(config["sizes"]):
            left = x + 8 + position * 96
            sample = source.resize((points, points), Image.Resampling.LANCZOS)
            canvas.paste(sample, (left, y + 459), sample)
            draw.text((left, y + 526), str(points), font=font(14), fill="#687585")
        if not spec["identifiers"]:
            draw.text((x + 208, y + 3), "补充素材", font=font(16), fill="#687585")
    target = ROOT / "previews" / f"piggy-cursors-v{config['version']}.png"
    target.parent.mkdir(exist_ok=True)
    canvas.save(target, optimize=True)
    return target


def make_distribution(config: dict, theme_files: list[Path], preview_file: Path) -> None:
    """Package only intentional deliverables; never private references or drafts."""
    version = str(config["version"])
    destination = ROOT / "dist"
    destination.mkdir(exist_ok=True)
    archive_path = destination / f"piggy-cursors-v{version}.zip"
    files = [(path, path.name) for path in theme_files]
    files += [
        (ROOT / "docs" / "USAGE.md", "使用说明.md"),
        (ROOT / "CREDITS.md", "素材来源.md"),
        (preview_file, "preview.png"),
    ]
    for role, spec in config["cursors"].items():
        if not spec["identifiers"]:
            files.append((ASSETS / spec["source"], f"extras/{role}.png"))
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, name in files:
            archive.write(path, name)
    checksums = []
    for path in [*theme_files, archive_path]:
        name = path.name if path == archive_path else f"../themes/v{version}/{path.name}"
        checksums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}")
    (destination / f"SHA256SUMS-v{version}.txt").write_text("\n".join(checksums) + "\n")
    print(f"Built {archive_path.relative_to(ROOT)}")


def build() -> None:
    config = json.loads((ASSETS / "theme.json").read_text())
    images, geometry = load_artwork(config)
    version = str(config["version"])
    theme_dir = ROOT / "themes" / f"v{version}"
    png_dir = ASSETS / "cursors"
    theme_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(exist_ok=True)
    mapped_roles = sum(bool(spec["identifiers"]) for spec in config["cursors"].values())
    identifiers = [identifier for spec in config["cursors"].values() for identifier in spec["identifiers"]]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("A system cursor is assigned to multiple artworks")
    manifest = {
        "version": config["version"], "artwork_count": len(images),
        "mapped_role_count": mapped_roles, "identifier_count": len(identifiers), "themes": [],
    }
    theme_files = []
    for points in config["sizes"]:
        cursors, metadata = {}, {}
        for role, spec in config["cursors"].items():
            square, shape = images[role], geometry[role]
            representations = []
            for scale in (1, 2):
                rendered = square.resize((points * scale, points * scale), Image.Resampling.LANCZOS)
                payload = png_bytes(rendered)
                representations.append(payload)
                (png_dir / f"{role}-{points}pt@{scale}x.png").write_bytes(payload)
            hotspot = [coordinate * points / square.width for coordinate in shape["canvas_hotspot"]]
            entry = {
                "FrameCount": 1, "FrameDuration": 1.0,
                "HotSpotX": hotspot[0], "HotSpotY": hotspot[1],
                "PointsWide": float(points), "PointsHigh": float(points),
                "Representations": representations,
            }
            for identifier in spec["identifiers"]:
                cursors[identifier] = copy.deepcopy(entry)
            metadata[role] = {
                **shape, "hotspot_points": hotspot, "representations_px": [points, points * 2],
                "mapped": bool(spec["identifiers"]),
            }
        name = config["name"] if points == config["default_size"] else f"{config['name']} {points}pt"
        cape = {
            "Animate": False, "Author": config["author"], "CapeName": name,
            "CapeVersion": config["version"], "Cloud": False, "Cursors": cursors,
            "HiDPI": True, "Identifier": f"{config['identifier']}.{points}pt",
            "MinimumVersion": 2.0, "Version": 2.0,
        }
        path = theme_dir / f"piggy-cursors-v{version}-{points}pt.cape"
        path.write_bytes(plistlib.dumps(cape, fmt=plistlib.FMT_XML, sort_keys=True))
        theme_files.append(path)
        manifest["themes"].append({
            "file": str(path.relative_to(ROOT / "themes")), "size_points": points, "cursors": metadata,
        })
        print(f"Built {path.relative_to(ROOT)}: {mapped_roles} roles / {len(cursors)} identifiers")
    (ASSETS / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    preview_file = preview(images, config)
    make_distribution(config, theme_files, preview_file)


if __name__ == "__main__":
    build()
