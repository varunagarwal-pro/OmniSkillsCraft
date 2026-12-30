#!/usr/bin/env python3
"""Record a time-limited logcat from one device into raw.log, app.log and errors.log.

    python capture_logs.py --device 192.0.2.10:5555 --seconds 120 --label playback-stops --tag MyApp

Clears the device's log buffer first. Pass --keep-buffer to leave it alone.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ERRORS = re.compile(r"\s[EF]\s|FATAL|Exception|ANR in|Fatal signal|lowmemorykiller|lmkd|UnsatisfiedLinkError|\bError\b|\berror:")


SDK = [Path(folder) / "platform-tools" / name for folder in filter(None, (       # where the Android SDK usually is
    os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"), os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk"),
    Path.home() / "Library/Android/sdk", Path.home() / "Android/Sdk")) for name in ("adb", "adb.exe")]


def stop(process):
    """adb can hang when the device has left the network, so do not wait for it for ever."""
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--device", required=True, help="serial from 'adb devices', for example 192.0.2.10:5555")
    ap.add_argument("--seconds", type=int, default=90, help="how long to record (default 90)")
    ap.add_argument("--label", default="capture", help="short name of the problem")
    ap.add_argument("--tag", action="append", default=[], help="text that marks your app's lines; may be repeated")
    ap.add_argument("--out", type=Path, default=Path("temp/device-logs"), help="output folder")
    ap.add_argument("--keep-buffer", action="store_true", help="do not clear the log buffer first")
    args = ap.parse_args()

    adb = shutil.which("adb") or next((str(p) for p in SDK if p.is_file()), None)
    if not adb:
        sys.exit("adb was not found. Install the Android SDK platform tools or add them to PATH.")
    base = [adb, "-s", args.device]
    state = subprocess.run([*base, "get-state"], capture_output=True, text=True, timeout=20)
    if state.stdout.strip() != "device":
        sys.exit(f"{args.device} is not ready: {(state.stderr or state.stdout).strip()}")

    label = re.sub(r"[^A-Za-z0-9_-]+", "-", args.label)
    folder = args.out / f"{label}-{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 1000:03d}"
    if not args.keep_buffer and subprocess.run([*base, "logcat", "-c"], timeout=20).returncode:
        sys.exit("The log could not be cleared. Try again, or add --keep-buffer.")
    folder.mkdir(parents=True, exist_ok=True)

    raw = folder / "raw.log"
    print(f"Recording for {args.seconds} seconds. Reproduce the problem now.", flush=True)
    with open(raw, "wb") as f:
        process = subprocess.Popen([*base, "logcat", "-v", "threadtime"], stdout=f, stderr=subprocess.STDOUT)
        try:
            process.wait(timeout=args.seconds)
            print("WARNING: logcat stopped early. The device may have disconnected.")
        except subprocess.TimeoutExpired:
            pass
        except KeyboardInterrupt:
            print("Stopped by the user.")
        finally:
            stop(process)

    lines = raw.read_text(encoding="utf-8", errors="replace").splitlines()
    app = [x for x in lines if any(tag in x for tag in args.tag)]
    errors = [x for x in lines if ERRORS.search(x)]
    for name, part in (("app.log", app), ("errors.log", errors)):
        (folder / name).write_text("\n".join(part) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(lines)} lines, {len(app)} from the app, {len(errors)} possible errors\n{folder}")


if __name__ == "__main__":
    main()
