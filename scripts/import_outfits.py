#!/usr/bin/env python3
"""Publish an authorized outfit JSON export to Resort's static gallery.

Usage:
  python scripts/import_outfits.py --file approved-export.json --source partner --dry-run
  python scripts/import_outfits.py --file approved-export.json --source partner
  python scripts/import_outfits.py --feed https://example.com/approved-export.json --source partner

Export: {"outfits":[{"id":"123","name":"Example","creator":"Creator",
 "gender":"Male","versions":["Legacy","Enhanced"],"config":"raw config text",
 "imageBase64":"optional base64 image","imageType":"webp"}]}
Only use exports and feeds for which republication is authorized.
Existing manual listings are preserved. No source-site scraping or asset fetching.
"""
import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 64 * 1024 * 1024
CONFIG_LIMIT = 512 * 1024
IMAGE_LIMIT = 4 * 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def read_export(args):
    if args.file:
        with open(args.file, "rb") as f:
            data = f.read(LIMIT + 1)
    else:
        u = urlsplit(args.feed)
        if u.scheme != "https" or not u.hostname or u.username or u.password:
            raise ValueError("Feed must be an HTTPS URL without embedded credentials")
        req = urllib.request.Request(args.feed, headers={"Accept": "application/json",
            "User-Agent": "ResortOutfitImporter/1.0"})
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as response:
            data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Export exceeds 64 MiB; split into batches")
    return json.loads(data)

def clean(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 300:
        raise ValueError("Invalid " + label)
    return value.strip()

def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

def image_bytes(row):
    value = row.get("imageBase64")
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > (IMAGE_LIMIT * 4 // 3 + 8):
        raise ValueError("Image exceeds size limit")
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error) as e:
        raise ValueError("Invalid image encoding") from e
    ext = row.get("imageType")
    valid = ((ext == "png" and raw.startswith(b"\x89PNG\r\n\x1a\n")) or
             (ext == "jpg" and raw.startswith(b"\xff\xd8\xff")) or
             (ext == "webp" and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"))
    if not valid or len(raw) > IMAGE_LIMIT:
        raise ValueError("Unsupported image signature or size")
    return raw, ext

def normalize(row, source):
    if not isinstance(row, dict):
        raise ValueError("Outfit must be an object")
    raw_id = row.get("id")
    if isinstance(raw_id, int) and not isinstance(raw_id, bool):
        raw_id = str(raw_id)
    raw_id = clean(raw_id, "ID")
    ident = source + "-" + hashlib.sha256(raw_id.encode()).hexdigest()[:32]
    name, creator = clean(row.get("name"), "name"), clean(row.get("creator"), "creator")
    gender = row.get("character", row.get("gender", "Unspecified"))
    gender = gender.title() if isinstance(gender, str) else "Unspecified"
    if gender not in ("Male", "Female"):
        gender = "Unspecified"
    versions = row.get("versions", row.get("version", []))
    if isinstance(versions, str):
        versions = re.split(r"[,/ +]+", versions)
    if not isinstance(versions, list):
        raise ValueError("Invalid versions")
    versions = [v for v in ("Legacy", "Enhanced") if any(
        isinstance(x, str) and x.lower() == v.lower() for x in versions)]
    config = row.get("config", row.get("componentsJson"))
    if isinstance(config, (dict, list)):
        config = json.dumps(config, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if not isinstance(config, str) or not config.strip() or "\0" in config or re.match(r"\s*<(?:!doctype|html\b)", config, re.I):
        raise ValueError("Invalid configuration")
    raw = config.encode("utf-8")
    if len(raw) > CONFIG_LIMIT:
        raise ValueError("Configuration exceeds 512 KiB")
    def asset(data, ext):
        return "outfit-assets/imported/" + hashlib.sha256(data).hexdigest() + "." + ext
    file = asset(raw, "txt")
    result = {"id": ident, "source": source, "sourceId": raw_id, "name": name,
              "creator": creator, "character": gender, "version": " / ".join(versions) or "Unspecified",
              "versions": versions, "file": file}
    assets = {file: raw}
    image = image_bytes(row)
    if image:
        data, ext = image
        result["image"] = asset(data, ext)
        assets[result["image"]] = data
    return result, assets

def publish(root, export, source, dry_run=False):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", source):
        raise ValueError("Invalid source identifier")
    rows = export.get("outfits") if isinstance(export, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty outfits array")
    manifest = root / "outfits-public.json"
    current = json.loads(manifest.read_text(encoding="utf-8"))
    if current.get("schemaVersion") != 1 or not isinstance(current.get("outfits"), list):
        raise ValueError("Unexpected existing manifest format")
    old = {row["id"]: row for row in current["outfits"]}
    if len(old) != len(current["outfits"]):
        raise ValueError("Duplicate existing manifest IDs")
    items, assets = {}, {}
    for i, row in enumerate(rows):
        try:
            item, files = normalize(row, source)
            ident = item["id"]
            if ident in items and items[ident] != item:
                raise ValueError("Conflicting duplicate source ID")
            if ident in old and old[ident].get("source") != source:
                raise ValueError("ID collides with existing listing")
            items[ident] = item
            assets.update(files)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Record {i + 1}: {e}") from e
    added = sum(k not in old for k in items)
    updated = sum(k in old and old[k] != v for k, v in items.items())
    old.update(items)
    current["outfits"] = list(old.values())
    if not dry_run:
        for name, data in assets.items():
            path = root / name
            if not path.exists() or path.read_bytes() != data:
                atomic_write(path, data)
        if added or updated:
            atomic_write(manifest, (json.dumps(current, ensure_ascii=False, indent=2) + "\n").encode())
    return {"added": added, "updated": updated, "unchanged": len(items)-added-updated,
            "total": len(old), "dryRun": dry_run}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--file")
    g.add_argument("--feed")
    p.add_argument("--source", required=True)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()
    try:
        print(json.dumps(publish(ROOT, read_export(args), args.source, args.dry_run)))
    except (OSError, ValueError, TypeError) as e:
        p.exit(1, f"Import failed: {e}\n")

if __name__ == "__main__":
    main()
