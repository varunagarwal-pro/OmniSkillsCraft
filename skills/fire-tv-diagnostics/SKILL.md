---
name: fire-tv-diagnostics
description: "Connects to a Fire TV or Android TV device over the network with ADB, records a labelled log while a problem is reproduced, and analyses it. Use when an app misbehaves on a real TV device, for crashes, freezes, playback or network problems or lost key presses, or when ADB cannot connect to a Fire TV Stick."
---

# Fire TV Diagnostics

## Overview

Record a clean, time-limited log of one reproduction, then draw conclusions only from what it shows. An old log or a description of the problem is not evidence of its cause.

## When to Use

- A problem appears on the TV but not in the emulator
- Investigating crashes, freezes, buffering or lost focus on a device
- Checking behaviour after installing a new build

**When NOT to use:** fixing the bug once the log shows its cause. Continue with `diagnosing-bugs`.

## The Process

### Step 1: Prepare the device

On Fire TV, open Settings, My Fire TV, About, and select the device name seven times to show Developer Options. Then turn on ADB debugging. The address is under About, Network. Menu names vary between versions.

The computer and the device must be on the same network. ADB gives full control of the device, so use it only on a network you trust, and turn it off afterwards.

### Step 2: Connect

If `adb` is not found, it is in the `platform-tools` folder of the Android SDK, by default `%LOCALAPPDATA%\Android\Sdk\platform-tools` on Windows, `~/Library/Android/sdk/platform-tools` on macOS and `~/Android/Sdk/platform-tools` on Linux.

Ask the user for the device's address. Do not assume one from an earlier session, because addresses change.

```bash
adb connect <device-ip>:5555
adb devices -l
```

Several devices can be connected at the same time. Use `-s <device-ip>:5555` in every later command, so that it cannot reach another device by mistake.

| Status | Action |
|---|---|
| `unauthorized` | Accept the prompt on the TV |
| `offline` | `adb disconnect <device-ip>:5555`, then connect again |
| Connection refused | ADB debugging is off, or the address is wrong |
| Timed out | The device is asleep, or on another network |

### Step 3: Record the details

```bash
adb -s <device> shell getprop ro.product.model
adb -s <device> shell getprop ro.build.version.release
adb -s <device> shell date
adb -s <device> shell dumpsys package <package>
```

Note the model, Android version, app version and the difference between the device's clock and yours. You need the last one to match log lines to what the user saw.

### Step 4: Capture one reproduction

The bundled script clears the log, records for a fixed time and separates the errors:

```bash
python scripts/capture_logs.py --device <device-ip>:5555 --seconds 120 --label playback-stops --tag MyApp --tag ActivityManager --tag ConnectivityService
```

`app.log` holds the lines with one of the tags, and is empty without any `--tag`. `ActivityManager` shows when the system stops or restarts the app, and `ConnectivityService` shows network changes. The script finds `adb` on the `PATH` or in the usual SDK folders.

Clearing the log deletes the device's earlier entries. If the problem has just happened, first save them with `adb -s <device> logcat -d`.

Tell the user when recording starts, and ask them to reproduce the problem and note the time.

### Step 5: Analyse

1. Read `errors.log` first, then `app.log`.
2. Go to the time the user reported and read outwards from there.
3. Look for the first abnormal line, not the loudest one.
4. Open `raw.log` when the filtered files do not explain the problem. The cause may lie in another process or the system.

| Search for | Suggests |
|---|---|
| `FATAL EXCEPTION`, `AndroidRuntime` | A crash in Java or Kotlin code |
| `Fatal signal`, `tombstone` | A crash in native code |
| `ANR in` | The main thread was blocked |
| `lowmemorykiller`, `lmkd` | The system stopped the process to free memory |
| `UnsatisfiedLinkError` | A native library is missing for this ABI |

### Step 6: Report

For each conclusion, quote the log lines with their times. Mark anything the log does not prove as a hypothesis, and name the test that would settle it.

### Step 7: Clean up

Logs can contain addresses, account names and tokens. Keep them out of Git, remove private values before sharing, and delete them when the work is finished.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Yesterday's log is close enough" | The app, network and device state have changed. Record again. |
| "I'll just leave logcat running" | Without limits the log mixes several events and is hard to read. |
| "The error in the log must be the cause" | Televisions log many harmless errors. Compare with a recording where it works. |

## Red Flags

- A device address written into a script
- A conclusion without log lines to support it
- A recording that does not cover the moment of failure
- Log files showing in `git status`

## Verification

- [ ] The recording covers the whole reproduction
- [ ] The device, Android and app versions are noted
- [ ] Every conclusion quotes log lines with times
- [ ] Unproven explanations are labelled as hypotheses
- [ ] No log file is tracked by Git
