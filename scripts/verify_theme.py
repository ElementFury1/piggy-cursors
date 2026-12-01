#!/usr/bin/env python3
"""Validate source provenance, geometry, embedded pixels and release contents."""

from __future__ import annotations

import hashlib
import io
import json
import math
import plistlib
import re
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
EXPECTED_ROLES = {
    "normal", "help", "working", "busy", "precision", "text", "handwriting",
    "unavailable", "resize-vertical", "resize-horizontal", "resize-nwse",
    "resize-nesw", "move", "alternate", "link",
}
EXTRAS = {"handwriting", "alternate"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify() -> None:
    config = json.loads((ASSETS / "theme.json").read_text())
    provenance = json.loads((ASSETS / "provenance.json").read_text())
    manifest = json.loads((ASSETS / "manifest.json").read_text())
    mapping = json.loads((ASSETS / "mapping-source.json").read_text())
    version = str(config["version"])
    specs = config["cursors"]
    assert set(specs) == EXPECTED_ROLES
    assert set(provenance["artwork"]) == EXPECTED_ROLES
    assert {r for r, s in specs.items() if not s["identifiers"]} == EXTRAS
    identifiers = [i for s in specs.values() for i in s["identifiers"]]
    assert len(identifiers) == len(set(identifiers)) == 35
    known = set(mapping["cursor_map"]) | set(mapping["legacy_named_cursors"])
    assert set(identifiers) <= known, "Invented system identifiers are not allowed"
    assert manifest["artwork_count"] == 15 and manifest["mapped_role_count"] == 13
    assert manifest["identifier_count"] == 35
    assert set((ASSETS / "source").glob("*.png")) == {ASSETS / s["source"] for s in specs.values()}

    normalized, shapes, source_records = {}, {}, {}
    for role, spec in specs.items():
        path = ASSETS / spec["source"]
        raw = path.read_bytes()
        approved = provenance["artwork"][role]
        assert sha256(raw) == approved["sha256"], f"{role}: approved source changed"
        assert approved["visually_approved"] is True
        original = Image.open(io.BytesIO(raw)).convert("RGBA")
        assert original.getchannel("A").getextrema() == (0, 255)
        width, height = original.size
        side = max(width, height)
        dx, dy = (side - width) // 2, (side - height) // 2
        square = Image.new("RGBA", (side, side))
        square.paste(original, (dx, dy))
        assert square.crop((dx, dy, dx + width, dy + height)).tobytes() == original.tobytes()
        x, y = spec["hotspot_pixels"]
        assert 0 <= x < width and 0 <= y < height
        assert original.getpixel((x, y))[3] >= 128
        normalized[role] = square
        shapes[role] = (side, dx, dy)
        source_records[role] = {
            "file": spec["source"], "sha256": approved["sha256"],
            "size": [width, height], "padding_offset": [dx, dy],
            "hotspot_pixels": [x, y], "mapped": bool(spec["identifiers"]),
        }

    checks, expected_png_paths = [], set()
    for theme in manifest["themes"]:
        points = theme["size_points"]
        path = ROOT / "themes" / theme["file"]
        cape = plistlib.loads(path.read_bytes())
        assert cape["CapeVersion"] == config["version"] and cape["Animate"] is False
        assert cape["Identifier"] == f"{config['identifier']}.{points}pt"
        assert set(cape["Cursors"]) == set(identifiers)
        assert set(theme["cursors"]) == EXPECTED_ROLES
        for role, spec in specs.items():
            side, dx, dy = shapes[role]
            x, y = spec["hotspot_pixels"]
            hotspot = [(x + dx) * points / side, (y + dy) * points / side]
            metadata = theme["cursors"][role]
            assert metadata["padding_offset"] == [dx, dy]
            assert metadata["canvas_size"] == side
            assert metadata["mapped"] == bool(spec["identifiers"])
            assert metadata["hotspot_points"] == hotspot
            expected_reps = []
            for scale in (1, 2):
                path_png = ASSETS / "cursors" / f"{role}-{points}pt@{scale}x.png"
                expected_png_paths.add(path_png)
                expected = normalized[role].resize((points * scale, points * scale), Image.Resampling.LANCZOS)
                exported = Image.open(path_png)
                assert exported.mode == "RGBA" and exported.size == expected.size
                assert exported.tobytes() == expected.tobytes(), f"{role}: exported PNG differs"
                expected_reps.append(expected)
            for identifier in spec["identifiers"]:
                entry = cape["Cursors"][identifier]
                assert entry["FrameCount"] == 1 and entry["FrameDuration"] == 1.0
                assert entry["PointsWide"] == entry["PointsHigh"] == points
                assert len(entry["Representations"]) == 2
                assert all(math.isfinite(entry[k]) for k in ["HotSpotX", "HotSpotY"])
                assert [entry["HotSpotX"], entry["HotSpotY"]] == hotspot
                for expected, payload in zip(expected_reps, entry["Representations"]):
                    embedded = Image.open(io.BytesIO(payload))
                    assert embedded.mode == "RGBA" and embedded.size == expected.size
                    assert embedded.tobytes() == expected.tobytes(), f"{identifier}: wrong image"
        checks.append({
            "file": str(path.relative_to(ROOT)), "sha256": sha256(path.read_bytes()),
            "size_points": points, "mapped_roles": 13, "identifiers": 35,
            "representations_per_identifier": 2,
        })
        print(f"PASS {path.name}: 13 roles, 35 entries, exact 1x/2x pixels and hotspots")

    assert set((ASSETS / "cursors").glob("*.png")) == expected_png_paths
    assert len(expected_png_paths) == 90
    theme_paths = {ROOT / record["file"] for record in checks}
    assert set((ROOT / "themes").rglob("*.cape")) == theme_paths, "Historical themes remain"
    assert not (ASSETS / "character-studies").exists() and not (ASSETS / "archive").exists()
    assert len(list((ROOT / "previews").glob("*.png"))) == 1
    assert not list((ROOT / "previews").glob("v0.*"))

    zip_path = ROOT / "dist" / f"piggy-cursors-v{version}.zip"
    expected_members = {path.name for path in theme_paths} | {
        "使用说明.md", "素材来源.md", "preview.png", "extras/handwriting.png", "extras/alternate.png",
    }
    with zipfile.ZipFile(zip_path) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == expected_members
        for path in theme_paths:
            assert archive.read(path.name) == path.read_bytes()
        for role in EXTRAS:
            assert archive.read(f"extras/{role}.png") == (ASSETS / specs[role]["source"]).read_bytes()
        assert archive.read("使用说明.md") == (ROOT / "docs/USAGE.md").read_bytes()
        assert archive.read("素材来源.md") == (ROOT / "CREDITS.md").read_bytes()
        assert archive.read("preview.png") == (ROOT / "previews" / f"piggy-cursors-v{version}.png").read_bytes()
    checksum_file = ROOT / "dist" / f"SHA256SUMS-v{version}.txt"
    for line in checksum_file.read_text().splitlines():
        digest, relative = line.split("  ", 1)
        assert sha256((checksum_file.parent / relative).read_bytes()) == digest

    for path in ROOT.rglob("*.md"):
        if any(part in {"work", ".venv", ".git"} for part in path.relative_to(ROOT).parts):
            continue
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if "://" not in link and not link.startswith("#"):
                destination = path.parent / link.split("#")[0]
                report_path = ASSETS / f"validation-v{version}.json"
                assert destination.exists() or destination.resolve() == report_path, (path, link)
    report = {
        "version": config["version"], "date": config["release_date"],
        "status": "static file validation passed",
        "artwork_count": 15, "mapped_role_count": 13, "supplementary_roles": sorted(EXTRAS),
        "identifier_count": 35, "exported_png_count": 90,
        "source_preservation": "approved PNG hashes match; padding preserves every source pixel",
        "runtime_status": "v0.5 not imported or applied; actual state triggering and hotspot feel remain unverified",
        "sources": source_records, "packages": checks,
        "distribution": {
            "file": str(zip_path.relative_to(ROOT)), "sha256": sha256(zip_path.read_bytes()),
            "members": sorted(expected_members), "references_or_drafts_included": False,
        },
        "cleanup": "only v0.5 themes, final sources and one current preview remain",
    }
    target = ASSETS / f"validation-v{version}.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("PASS provenance, transparent padding, 90 PNGs, ZIP contents, SHA-256, links and historical cleanup")


if __name__ == "__main__":
    verify()
