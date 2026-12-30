#!/usr/bin/env python3
"""Write an update manifest with the size and SHA-256 of an APK. Uploads nothing.

    python make_manifest.py app.apk --name 2.4.0 --code 58 --url https://downloads.example.com/app-2.4.0.apk --out update.json
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("apk", type=Path)
    ap.add_argument("--name", required=True, help="version name")
    ap.add_argument("--code", required=True, type=int, help="version code")
    ap.add_argument("--url", required=True, help="public address of the APK")
    ap.add_argument("--notes", default="", help="release notes")
    ap.add_argument("--out", type=Path, default=Path("update.json"))
    args = ap.parse_args()
    if not args.url.startswith("https://"):
        ap.error("--url must start with https://")
    if args.out.resolve() == args.apk.resolve():
        ap.error("--out must not be the APK itself")
    sys.stdout.reconfigure(encoding="utf-8")

    with open(args.apk, "rb") as f:
        sha256 = hashlib.file_digest(f, "sha256").hexdigest()
    manifest = {
        "versionName": args.name,
        "versionCode": args.code,
        "apkUrl": args.url,
        "sha256": sha256,
        "size": args.apk.stat().st_size,
        "releaseNotes": args.notes,
    }
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    args.out.write_text(text, encoding="utf-8", newline="\n")
    print(text + f"Written to {args.out}")


if __name__ == "__main__":
    main()
