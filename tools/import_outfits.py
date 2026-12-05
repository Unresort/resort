#!/usr/bin/env python3
"""Import a creator-authorized outfit feed or local pack into Resort's World.

Feed/pack manifest: {"outfits":[{"name":"Example","creator":"Creator",
"character":"Male","version":"Legacy","file":"example.json",
"image":"example.webp"}]}. Paths are relative to the manifest.
No HTML crawling, login, paywall bypass, or third-party site-specific extraction.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

MAX_CONFIG = 512 * 1024
MAX_IMAGE = 2 * 1024 * 1024
MAX_FEED = 16 * 1024 * 1024
CONFIG_EXT = {".json", ".xml", ".txt", ".ini", ".outfit"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def origin(url):
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        raise ValueError("Remote sources must use HTTPS without URL credentials")
    return (p.scheme, p.hostname.lower(), p.port or 443)

def read_remote(url, limit, allowed_origin):
    if origin(url) != allowed_origin:
        raise ValueError("Cross-origin assets are not allowed")
    time.sleep(0.5)
    req = Request(url, headers={"User-Agent": "ResortAuthorizedOutfitImporter/1.0"})
    with build_opener(NoRedirect()).open(req, timeout=20) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Remote asset exceeds size limit")
    return data

def read_local(root, name, limit):
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Asset must be a regular file inside the pack")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Local asset exceeds size limit")
    return data

def validate_config(data):
    text = data.decode("utf-8")
    clean = text.lstrip("\ufeff \t\r\n")
    if not clean or "\x00" in text or clean.lower().startswith(("<html", "<!doctype html")):
        raise ValueError("Not a supported UTF-8 text configuration")

def validate_image(data, ext):
    if ext == ".png":
        valid = data.startswith(b"\x89PNG\r\n\x1a\n")
    elif ext in {".jpg", ".jpeg"}:
        valid = data.startswith(b"\xff\xd8\xff")
    else:
        valid = len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if not valid:
        raise ValueError("Image signature does not match extension")

def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--pack", type=Path, help="Local manifest JSON")
    source.add_argument("--feed", help="Authorized HTTPS manifest URL")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--authorized", action="store_true", help="Confirm permission to republish all entries and assets")
    parser.add_argument("--apply", action="store_true", help="Write files; default is dry run")
    args = parser.parse_args()
    if not args.authorized:
        parser.error("Confirm redistribution permission with --authorized")
    root = args.root.resolve()
    manifest = root / "outfits-public.json"
    current = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {"schemaVersion": 1, "outfits": []}
    if current.get("schemaVersion") != 1 or not isinstance(current.get("outfits"), list):
        raise ValueError("Invalid existing catalog")
    if args.feed:
        allowed = origin(args.feed)
        raw = read_remote(args.feed, MAX_FEED, allowed)
        def read_asset(name, limit):
            return read_remote(urljoin(args.feed, name), limit, allowed)
    else:
        pack = args.pack.resolve()
        raw = read_local(pack.parent, pack.name, MAX_FEED)
        def read_asset(name, limit):
            return read_local(pack.parent, name, limit)
    entries = json.loads(raw)
    if not isinstance(entries, dict) or not isinstance(entries.get("outfits"), list):
        raise ValueError("Feed must contain an outfits array")
    known = {row["id"] for row in current["outfits"]}
    added, skipped, failed = 0, 0, 0
    staging = tempfile.TemporaryDirectory(prefix='resort-outfits-')
    staged_root = Path(staging.name)
    for index, row in enumerate(entries["outfits"], 1):
        try:
            name, creator = row["name"].strip(), row["creator"].strip()
            if not name or not creator or len(name) > 160 or len(creator) > 160:
                raise ValueError("Name and creator required (max 160 characters)")
            file = row["file"]
            ext = Path(urlsplit(file).path).suffix.lower()
            if ext not in CONFIG_EXT:
                raise ValueError("Unsupported config extension")
            config = read_asset(file, MAX_CONFIG)
            validate_config(config)
            digest = hashlib.sha256(config).hexdigest()
            if digest in known:
                skipped += 1
                continue
            item = {"id": digest, "name": name, "creator": creator,
                    "character": row.get("character") if row.get("character") in ("Male", "Female") else "Unspecified",
                    "version": row.get("version") if row.get("version") in ("Legacy", "Enhanced") else "Unspecified",
                    "file": f"outfit-assets/{digest}{ext}"}
            image = None
            if row.get("image"):
                image_ext = Path(urlsplit(row["image"]).path).suffix.lower()
                if image_ext not in IMAGE_EXT:
                    raise ValueError("Unsupported image extension")
                image = read_asset(row["image"], MAX_IMAGE)
                validate_image(image, image_ext)
                item["image"] = f"outfit-assets/{digest}{image_ext}"
            if args.apply:
                write_atomic(staged_root / item["file"], config)
                if image is not None:
                    write_atomic(staged_root / item["image"], image)
            current["outfits"].append(item)
            known.add(digest)
            added += 1
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            failed += 1
            print(f"Entry {index} rejected: {exc}")
    if args.apply and not failed:
        for asset in (staged_root / "outfit-assets").glob("*"):
            destination = root / "outfit-assets" / asset.name
            write_atomic(destination, asset.read_bytes())
        write_atomic(manifest, (json.dumps(current, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    staging.cleanup()
    label = "Import rejected; nothing published" if args.apply and failed else "Applied" if args.apply else "Dry run"
    print(f"{label}: {added} valid new, {skipped} duplicates, {failed} rejected")
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(main())
