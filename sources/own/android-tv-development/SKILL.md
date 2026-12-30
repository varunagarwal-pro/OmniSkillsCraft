---
name: android-tv-development
description: "Builds Android TV, Google TV and Fire TV interfaces that work with a remote control: launcher and banner declarations, D-pad focus, readable layouts and overscan margins. Use when adding TV support to an Android app, creating a TV screen, fixing a control that cannot be reached with the remote, or when the app does not appear on the TV home screen."
---

# Android TV Development

## Overview

A television has no touchscreen and is watched from about three metres away. Every control must be reachable with up, down, left, right and select, and the focused item must be obvious from the sofa.

## When to Use

- Adding TV support to an existing app
- Creating or changing a TV screen
- Fixing focus that is lost, trapped or invisible
- Finding out why an app does not appear on the TV home screen

**When NOT to use:** capturing logs from a device (`fire-tv-diagnostics`), or keeping a background service running (`android-service-reliability`).

## The Process

### Step 1: Declare TV support

In `AndroidManifest.xml`:

```xml
<uses-feature android:name="android.software.leanback" android:required="false" />
<uses-feature android:name="android.hardware.touchscreen" android:required="false" />

<application android:banner="@drawable/tv_banner">
    <activity android:name=".MainActivity" android:exported="true">
        <intent-filter>
            <action android:name="android.intent.action.MAIN" />
            <category android:name="android.intent.category.LAUNCHER" />
            <category android:name="android.intent.category.LEANBACK_LAUNCHER" />
        </intent-filter>
    </activity>
</application>
```

- Without `LEANBACK_LAUNCHER`, the app does not appear on the home screen.
- The banner is 320 by 180 pixels at xhdpi and contains the app's name.
- Some permissions imply hardware that televisions lack. Declare `android.hardware.camera`, `android.hardware.telephony`, `android.hardware.microphone`, `android.hardware.location.gps` and `android.hardware.faketouch` as not required, or the app store hides the app from televisions.
- For an app made only for TV, set `leanback` to required.

### Step 2: Leave the edges free

Some televisions cut off the edges of the picture. Keep text and controls **48 dp** from the left and right edges and **27 dp** from the top and bottom. Backgrounds may fill the whole screen.

### Step 3: Make it readable from a distance

- Use body text of at least 14 sp, and preferably 16 sp or more. Use 20 sp or more for headings.
- Show few choices at once, and keep lines short.
- Avoid pure white backgrounds and thin fonts.

### Step 4: Design the focus

- Every interactive element is focusable and has a clear focused state: a border, a change of scale or a strong change of colour. Colour alone is not enough.
- In View-based layouts, one shared drawable with a focused state, set as `android:background` together with `android:focusable="true"` and `android:focusableInTouchMode="false"`, gives buttons, cards, switches and list rows the same look.
- Set the initial focus on each screen to the most likely action.
- When the user returns to a screen, restore focus to where it was.
- The system usually finds the next element by position. Set `nextFocusUp`, `nextFocusDown`, `nextFocusLeft` and `nextFocusRight` only where that goes wrong.
- For Jetpack Compose, use the TV Material components and `focusRestorer`, and avoid custom focus code where a component already handles it.

### Step 5: Handle the remote

- Back always leads one level up, and from the first screen out of the app.
- Playback responds to the play/pause, rewind and fast-forward keys.
- Avoid text entry where you can. Offer sign-in with a code shown on the screen.

### Step 6: Test with keys only

Do not use a mouse, even in the emulator:

```bash
adb shell input keyevent KEYCODE_DPAD_DOWN
adb shell input keyevent KEYCODE_DPAD_RIGHT
adb shell input keyevent KEYCODE_DPAD_CENTER
adb shell input keyevent KEYCODE_BACK
```

With View-based layouts, run `adb shell uiautomator dump /sdcard/ui.xml`, then `adb shell cat /sdcard/ui.xml`: the element with `focused="true"` has the focus. `adb shell dumpsys window | grep mCurrentFocus` shows which window receives the keys, for example when a dialog has taken them. With several devices connected, add `-s <device>` to each command.

Reach every element on every screen in all four directions. A place that you cannot leave, or a button that you cannot reach, is a bug.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It works with the mouse in the emulator" | The user has a remote. A control that cannot take focus cannot be used. |
| "The default highlight is enough" | It is hard to see from three metres, especially on a poor screen. |
| "The phone layout will do" | Its text is too small, and its menus and gestures do not exist on a TV. |

## Red Flags

- An action available only by touch, swipe or long press
- Focus that disappears after a dialog closes or a list refreshes
- Content touching the edge of the screen
- A screen that opens with nothing focused

## Verification

- [ ] The app and its banner appear on the TV home screen
- [ ] Every action on every screen was reached with key events only
- [ ] The focused element is always visible
- [ ] Focus returns to the right place after Back
- [ ] Text and controls are inside the safe margins
- [ ] Tested on a device or emulator at 1080p
