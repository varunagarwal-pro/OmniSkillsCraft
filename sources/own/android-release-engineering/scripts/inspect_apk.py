#!/usr/bin/env python3
"""List the native libraries in an APK by ABI, and report any that an ABI is missing.

    python inspect_apk.py app-release.apk
"""
import argparse
import sys
import zipfile
from collections import defaultdict


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("apk")
    args = ap.parse_args()
    libs = defaultdict(set)
    try:
        with zipfile.ZipFile(args.apk) as apk:
            names = apk.namelist()
    except (OSError, zipfile.BadZipFile) as e:
        sys.exit(f"{args.apk} is not a readable APK: {e}")
    for name in names:
        parts = name.split("/")
        if len(parts) == 3 and parts[0] == "lib" and parts[2].endswith(".so"):
            libs[ascii(parts[1])[1:-1]].add(ascii(parts[2])[1:-1])
    if not libs:
        print("No native libraries.")
        return
    every = set().union(*libs.values())
    failed = False
    for abi, names in sorted(libs.items()):
        print(f"{abi}: {len(names)} libraries")
        for missing in sorted(every - names):
            print(f"  MISSING {missing}")
            failed = True
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
