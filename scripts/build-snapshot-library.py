#!/usr/bin/env python3
"""Build only the explicitly listed public ZIPs from sources/archives.

Build: python scripts/build-snapshot-library.py --source-dir /path/to/zips
Build one catalog entry without touching the others: add --only <asset-id>
Check tracked metadata: python scripts/build-snapshot-library.py --check
Check release archives too: add --archives
Building GIF previews / normalized walking GIFs requires Pillow >= 10.
GIF and transparent WebM media are copied unchanged into the public ZIP.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/Maxwilldoit/Pets"
RAW = "https://raw.githubusercontent.com/Maxwilldoit/Pets/main"
LICENSE = "未单独声明素材许可"
VERSION = "1.0.0"
EVENTS = {"capture.success", "capture.failure", "recording.started", "recording.stopped",
          "recording.failure", "polish.success", "polish.failure", "shortcuts.paused", "shortcuts.resumed"}
STATES = {"recording", "shortcuts-paused"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def normalized_walk(data, idle, anchor):
    """Wide travelling GIFs become in-place walking on the idle canvas.

    Keep each frame's vertical movement and timing; follow the character horizontally.
    This also keeps GIF dimensions consistent with Snapshot's layout manifest.
    """
    from PIL import Image, ImageSequence
    image = Image.open(io.BytesIO(data))
    frames = [(frame.convert("RGBA"), frame.info.get("duration", 100)) for frame in ImageSequence.Iterator(image)]
    tallest = max(frame.getbbox()[3] - frame.getbbox()[1] for frame, _ in frames if frame.getbbox())
    idle_box = idle.getbbox()
    idle_height = idle_box[3] - idle_box[1]
    scale = idle_height / tallest if tallest > idle_height * 1.15 else 1
    if scale != 1:
        frames = [(frame.resize((round(frame.width * scale), round(frame.height * scale)), Image.Resampling.NEAREST), delay)
                  for frame, delay in frames]
    bottom = max(frame.getbbox()[3] for frame, _ in frames if frame.getbbox())
    result, delays = [], []
    for frame, delay in frames:
        canvas = Image.new("RGBA", idle.size)
        box = frame.getbbox()
        if box:
            left = round(anchor[0] - (box[0] + box[2]) / 2)
            canvas.alpha_composite(frame, (left, round(anchor[1] - bottom)))
        # Reserve palette index 255 for transparent pixels, avoiding GIF trails.
        indexed = canvas.convert("RGB").quantize(colors=255)
        indexed.paste(255, mask=canvas.getchannel("A").point(lambda alpha: 255 if alpha < 128 else 0))
        indexed.info["transparency"] = 255
        result.append(indexed)
        delays.append(delay)
    output = io.BytesIO()
    result[0].save(output, format="GIF", save_all=True, append_images=result[1:], duration=delays,
                   loop=0, disposal=2, transparency=255, optimize=False)
    return output.getvalue()


def validate_behavior(spec_id, behavior, available):
    if not isinstance(behavior, dict):
        raise ValueError(f"{spec_id}: behavior must be an object")
    ref_w = behavior.get("referenceWidth", 0)
    if not isinstance(ref_w, (int, float)) or ref_w <= 0:
        raise ValueError(f"{spec_id}: behavior.referenceWidth must be > 0")
    weights = behavior.get("weights")
    if not isinstance(weights, dict) or set(weights) != {"idle", "turn", "move", "action"}:
        raise ValueError(f"{spec_id}: behavior.weights must define idle/turn/move/action")
    if not all(isinstance(v, (int, float)) and v >= 0 for v in weights.values()):
        raise ValueError(f"{spec_id}: behavior.weights must be non-negative numbers")

    referenced = []
    for pool_key in ("idle", "clicks", "drag", "turn"):
        pool = behavior.get(pool_key, [])
        if not isinstance(pool, list) or not all(isinstance(item, str) for item in pool):
            raise ValueError(f"{spec_id}: behavior.{pool_key} must be a list of strings")
        referenced.extend(pool)
    if not behavior.get("idle") or not behavior.get("drag") or not behavior.get("clicks"):
        raise ValueError(f"{spec_id}: behavior must include non-empty idle, drag, and clicks")

    sleep = behavior.get("sleep")
    if sleep is not None:
        if not isinstance(sleep, dict) or set(sleep) != {"start", "loop", "end"}:
            raise ValueError(f"{spec_id}: behavior.sleep must define start/loop/end")
        for phase, entries in sleep.items():
            if not isinstance(entries, list) or not entries or not all(isinstance(item, str) for item in entries):
                raise ValueError(f"{spec_id}: behavior.sleep.{phase} must be a non-empty list of strings")
            referenced.extend(entries)

    for move in behavior.get("moves", []):
        if not isinstance(move, dict) or not isinstance(move.get("entry"), str):
            raise ValueError(f"{spec_id}: invalid behavior.moves item")
        for field in ("minDistance", "maxDistance", "leadMs", "tailMs"):
            if not isinstance(move.get(field), (int, float)) or move[field] < 0:
                raise ValueError(f"{spec_id}: invalid behavior.moves.{field}")
        if move["maxDistance"] < move["minDistance"] or move["maxDistance"] <= 0:
            raise ValueError(f"{spec_id}: behavior.moves maxDistance must be >= minDistance and > 0")
        referenced.append(move["entry"])

    for category in behavior.get("categories", []):
        if (not isinstance(category, dict) or not isinstance(category.get("id"), str)
                or not isinstance(category.get("weight"), (int, float)) or category["weight"] <= 0
                or not isinstance(category.get("entries"), list) or not category["entries"]
                or not all(isinstance(item, str) for item in category["entries"])):
            raise ValueError(f"{spec_id}: invalid behavior.categories item")
        referenced.extend(category["entries"])

    interactions = behavior.get("interactions")
    if interactions is not None:
        if not isinstance(interactions, dict) or not set(interactions) <= {"throw", "slingshot", "sleep"}:
            raise ValueError(f"{spec_id}: invalid behavior.interactions")
        if not all(isinstance(v, bool) for v in interactions.values()):
            raise ValueError(f"{spec_id}: behavior.interactions values must be booleans")

    missing = sorted({entry for entry in referenced if entry not in available})
    if missing:
        raise ValueError(f"{spec_id}: behavior references missing media: {missing}")


def build(source_dir, only=None):
    config = read_json(ROOT / "catalog/sources.json")
    destination = ROOT / "dist" / config["release"]
    destination.mkdir(parents=True, exist_ok=True)
    catalog_path = ROOT / "catalog.json"
    previous = read_json(catalog_path)["assets"] if catalog_path.is_file() else []
    existing = {asset["id"]: asset for asset in previous}
    assets = []
    for spec in config["assets"]:
        if only and spec["id"] not in only:
            if spec["id"] in existing:
                assets.append(existing[spec["id"]])
            continue
        # Never enumerate the input folder: this file is the publication allowlist.
        source = source_dir / spec["source"]
        with ZipFile(source) as archive:
            media = {
                name: archive.read(name)
                for name in archive.namelist()
                if name.lower().endswith((".gif", ".webm"))
            }
            manifest = json.loads(archive.read("pet.json")) if "pet.json" in archive.namelist() else None
        if not media or spec["idle"] not in media:
            raise ValueError(f"{spec['id']}: idle media is missing from {spec['source']}")
        gifs = {name: data for name, data in media.items() if name.lower().endswith(".gif")}
        idle = None
        box = None
        if manifest is None:
            if gifs:
                from PIL import Image
                idle = Image.open(io.BytesIO(gifs[spec["idle"]])).convert("RGBA")
                box = idle.getbbox()
                anchor = [(box[0] + box[2]) / 2, box[3]]
                base = {"width": idle.width, "height": idle.height, "anchor": anchor}
            elif spec.get("base"):
                base = spec["base"]
            else:
                raise ValueError(f"{spec['id']}: WebM source needs a base canvas")
            if (not isinstance(base.get("width"), (int, float)) or base["width"] <= 0
                    or not isinstance(base.get("height"), (int, float)) or base["height"] <= 0
                    or not isinstance(base.get("anchor"), list) or len(base["anchor"]) != 2):
                raise ValueError(f"{spec['id']}: invalid base canvas")
            manifest = {"version": 1, "base": base, "animations": {}}
        base = manifest["base"]
        anchor = base["anchor"]
        for entry in spec.get("normalizeWalks", []):
            if idle is None:
                from PIL import Image
                idle = Image.open(io.BytesIO(gifs[spec["idle"]])).convert("RGBA")
                box = idle.getbbox()
            gifs[entry] = normalized_walk(gifs[entry], idle, anchor)
        for name, data in {**media, **gifs}.items():
            if name.lower().endswith(".webm"):
                point = anchor
            else:
                from PIL import Image
                image = Image.open(io.BytesIO(data)).convert("RGBA")
                bounds = image.getbbox()
                point = anchor if image.size == (base["width"], base["height"]) else [(bounds[0] + bounds[2]) / 2, bounds[3]]
            manifest["animations"].setdefault(name, {"anchor": point})

        # Dedicated copies let feedback mappings coexist with click-to-cycle originals.
        aliases = {}
        if gifs:
            for action in ("success", "failure", "recording", "paused", "resumed"):
                if action not in spec:
                    continue
                entry = spec[action]
                alias = f"feedback/{action}.gif"
                gifs[alias] = gifs[entry]
                manifest["animations"][alias] = dict(manifest["animations"][entry])
                aliases[action] = alias
            manifest["events"] = {}
            for event in ("capture.success", "polish.success", "recording.stopped"):
                manifest["events"][event] = aliases["success"]
            if "failure" in aliases:
                for event in ("capture.failure", "polish.failure", "recording.failure"):
                    manifest["events"][event] = aliases["failure"]
            manifest["events"]["recording.started"] = aliases.get("resumed", aliases["success"])
            manifest["events"]["shortcuts.resumed"] = aliases.get("resumed", aliases["success"])
            manifest["events"]["shortcuts.paused"] = aliases["paused"]
            manifest["states"] = {"shortcuts-paused": aliases["paused"]}
            if "recording" in aliases:
                manifest["states"]["recording"] = aliases["recording"]
        else:
            event_entries = spec.get("events", {})
            state_entries = spec.get("states", {})
            unknown = set(event_entries) - EVENTS | set(state_entries) - STATES
            missing = {entry for entry in [*event_entries.values(), *state_entries.values()] if entry not in media}
            if unknown:
                raise ValueError(f"{spec['id']}: unknown events or states: {sorted(unknown)}")
            if missing:
                raise ValueError(f"{spec['id']}: mapped media is missing: {sorted(missing)}")
            manifest["events"] = dict(event_entries)
            manifest["states"] = dict(state_entries)
        all_media = {**media, **gifs}
        if "behavior" in spec:
            validate_behavior(spec["id"], spec["behavior"], all_media)
            manifest["behavior"] = spec["behavior"]
        write_json(ROOT / f"catalog/manifests/{spec['id']}.json", manifest)
        asset_version = spec.get("version", VERSION)
        asset_license = spec.get("licenseStatus", LICENSE)
        file_name = f"{spec['id']}-{asset_version}.zip"
        upstream = f"\n上游素材：{spec['sourceUrl']}" if spec.get("sourceUrl") else ""
        extra_notice = f"\n{spec['licenseNotice']}" if spec.get("licenseNotice") else ""
        usage_note = (
            "本素材依上述协议授权（严禁任何形式商业化使用）。"
            if asset_license != LICENSE
            else "公开提供下载不表示授予开放许可或商业使用许可。"
        )
        license_text = f"{spec['name']}\n素材许可：{asset_license}。\n{usage_note}\n来源：{REPOSITORY}{upstream}{extra_notice}\n"
        contents = {**all_media, "pet.json": (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode(),
                    "ASSET-LICENSE.txt": license_text.encode()}
        with ZipFile(destination / file_name, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
            for name, data in sorted(contents.items()):
                if ".." in PurePosixPath(name).parts or PurePosixPath(name).is_absolute():
                    raise ValueError(f"Unsafe archive entry: {name}")
                info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                archive.writestr(info, data)
        data = (destination / file_name).read_bytes()
        preview_path = ROOT / f"catalog/previews/{spec['id']}.png"
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        if gifs:
            from PIL import Image
            if idle is None:
                idle = Image.open(io.BytesIO(gifs[spec["idle"]])).convert("RGBA")
                box = idle.getbbox()
            preview = idle.crop(box)
            preview.thumbnail((128, 128), Image.Resampling.LANCZOS)
            canvas = Image.new("RGBA", (144, 144))
            canvas.alpha_composite(preview, ((144 - preview.width) // 2, 136 - preview.height))
            canvas.save(preview_path, optimize=True)
        elif not preview_path.is_file():
            raise ValueError(f"{spec['id']}: keep a tracked 144x144 PNG preview for WebM sources")
        assets.append({"id": spec["id"], "name": spec["name"], "description": spec["description"],
                       "tags": spec["tags"], "version": asset_version, "file": file_name,
                       "sizeBytes": len(data), "sha256": hash_bytes(data), "sourceSha256": hash_bytes(source.read_bytes()),
                       "downloadUrl": f"{REPOSITORY}/releases/download/{config['release']}/{file_name}",
                       "previewUrl": f"{RAW}/catalog/previews/{spec['id']}.png", "licenseStatus": asset_license})
        print(f"Built {spec['id']}: {len(media)} media files, {len(data)} bytes")
    write_json(ROOT / "catalog.json", {"version": 1, "assets": assets})
    (destination / "SHA256SUMS.txt").write_text("".join(f"{asset['sha256']}  {asset['file']}\n" for asset in assets), encoding="utf-8")


def check(archives=False, only=None):
    config = read_json(ROOT / "catalog/sources.json")
    catalog = read_json(ROOT / "catalog.json")
    assert catalog["version"] == 1
    assets = catalog["assets"]
    assert len({a["id"] for a in assets}) == len(assets)
    specs_by_id = {s["id"]: s for s in config["assets"]}
    assert {a["id"] for a in assets} == set(specs_by_id)
    for asset in assets:
        spec = specs_by_id[asset["id"]]
        expected_version = spec.get("version", VERSION)
        expected_license = spec.get("licenseStatus", LICENSE)
        assert re.fullmatch(r"[a-z0-9-]{1,64}", asset["id"])
        assert asset["version"] == expected_version
        assert asset["file"] == f"{asset['id']}-{asset['version']}.zip"
        assert asset["downloadUrl"] == f"{REPOSITORY}/releases/download/{config['release']}/{asset['file']}"
        assert asset["previewUrl"] == f"{RAW}/catalog/previews/{asset['id']}.png"
        assert re.fullmatch(r"[a-f0-9]{64}", asset["sha256"])
        assert 0 < asset["sizeBytes"] <= 100 * 1024 * 1024
        assert asset["licenseStatus"] == expected_license
        assert (ROOT / f"catalog/previews/{asset['id']}.png").is_file()
        manifest = read_json(ROOT / f"catalog/manifests/{asset['id']}.json")
        assert manifest["version"] == 1 and set(manifest["events"]) <= EVENTS and set(manifest["states"]) <= STATES
        assert all(entry in manifest["animations"] for entry in [*manifest["events"].values(), *manifest["states"].values()])
        if "behavior" in spec or "behavior" in manifest:
            assert manifest.get("behavior") == spec.get("behavior")
            validate_behavior(asset["id"], manifest["behavior"], set(manifest["animations"]))
        if archives:
            if only and asset["id"] not in only:
                continue
            path = ROOT / "dist" / config["release"] / asset["file"]
            data = path.read_bytes()
            assert len(data) == asset["sizeBytes"] and hash_bytes(data) == asset["sha256"]
            with ZipFile(io.BytesIO(data)) as archive:
                assert archive.testzip() is None
                assert json.loads(archive.read("pet.json")) == manifest
                for name in archive.namelist():
                    assert ".." not in PurePosixPath(name).parts and not PurePosixPath(name).is_absolute()
                    assert name.lower().endswith((".gif", ".webm")) or name in {"pet.json", "ASSET-LICENSE.txt"}
                for name in manifest["animations"]:
                    header = archive.read(name)[:6]
                    if name.lower().endswith(".gif"):
                        assert header in (b"GIF87a", b"GIF89a")
                    else:
                        assert header.startswith(b"\x1a\x45\xdf\xa3"), name
    print(f"Validated {len(assets)} public catalog entries" + (" and release ZIPs" if archives else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path)
    parser.add_argument("--only", action="append", default=[],
                        help="build only these asset ids; other catalog entries stay unchanged")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--archives", action="store_true")
    args = parser.parse_args()
    if args.source_dir:
        build(args.source_dir, set(args.only) or None)
        check(True, set(args.only) or None)
    elif args.check:
        check(args.archives, set(args.only) or None)
    else:
        parser.error("provide --source-dir or --check")
