---
name: android-service-reliability
description: "Keeps long-running Android services such as VPN, DNS, media and sync services running through memory pressure, Doze and reboots, using the correct foreground service type. Use when a background service stops by itself, a VPN drops while another app plays video, a foreground service crashes at start, or when targeting a newer Android version changes the service rules."
---

# Android Service Reliability

## Overview

Android will stop your process sooner or later, especially on TV devices with 1 to 2 GB of memory. Tell the system why the service must run, and make it recover correctly when it is stopped anyway.

## When to Use

- Creating or changing a foreground service or `VpnService`
- Investigating a service that stops after minutes or hours
- Raising `targetSdk`, which can change foreground service rules
- Restoring a service after a reboot or an app update

**When NOT to use:** work that can wait or run periodically. Use WorkManager; it survives restarts and needs no permanent notification.

## The Process

### Step 1: Choose the right mechanism

| Need | Use |
|---|---|
| Work the user notices while it runs | Foreground service |
| Deferred or periodic work | WorkManager |
| A VPN or local DNS filter | `VpnService` running in the foreground |

### Step 2: Declare the service correctly

From Android 14 (API 34), each foreground service needs a type and the matching permission. A missing one causes a crash at start.

```xml
<uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
<uses-permission android:name="android.permission.FOREGROUND_SERVICE_SYSTEM_EXEMPTED" />
<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />

<service
    android:name=".TunnelService"
    android:exported="false"
    android:foregroundServiceType="systemExempted"
    android:permission="android.permission.BIND_VPN_SERVICE">
    <intent-filter>
        <action android:name="android.net.VpnService" />
    </intent-filter>
</service>
```

`systemExempted` is allowed only for certain apps, including an active VPN app chosen in system settings. Other services use the type that describes their work, such as `mediaPlayback` or `connectedDevice`. Use `specialUse` only when none fits; Google Play reviews it. Check the current type list in the Android documentation, because the rules change between versions.

Ask for `POST_NOTIFICATIONS` at run time from Android 13 (API 33).

### Step 3: Start it correctly

- Create the notification channel first (needed from Android 8, API 26), with low importance so that it makes no sound. Pass an ongoing notification on this channel to `startForeground()`. Without a valid channel the app crashes.
- After `startForegroundService()`, call `startForeground()` within a few seconds, before slow work such as opening connections.
- From Android 12 (API 31), an app in the background usually may not start a foreground service. Start it from a user action or an allowed event, and handle `ForegroundServiceStartNotAllowedException`.

### Step 4: Recover after being stopped

- Return `START_STICKY` from `onStartCommand()` when the service must come back. The system then restarts it with a **null intent**, so read the configuration from storage and not from the intent.
- Save the desired state ("the user wants this on") and restore it after `BOOT_COMPLETED` and `MY_PACKAGE_REPLACED`.
- In an app that targets Android 15 (API 35) or higher, a `BOOT_COMPLETED` receiver may not start a `dataSync`, `camera`, `mediaPlayback`, `phoneCall`, `mediaProjection` or `microphone` service. Schedule WorkManager or show a notification instead.
- From the same version, `dataSync` and `mediaProcessing` services may run for only 6 hours in 24. Call `stopSelf()` in `onTimeout()`, or the app crashes. Use WorkManager for long synchronisation.
- For a VPN, handle `onRevoke()`: release everything and do not reconnect without the user. Offer the system's always-on VPN setting for protection across restarts.
- Reconnect with increasing delays when the network returns.

### Step 5: Use less memory

Many TV sticks have only 1 to 2 GB of memory, and a 4K video in another app takes most of it. The system stops large processes first. Release caches in `onTrimMemory()`, avoid keeping large lists in memory, and consider running the service in a separate process from the interface.

### Step 6: Treat battery exemptions as a last step

Ask the user for a battery optimisation exemption only if the core function breaks without it. Explain why. It needs the permission `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, which app stores restrict. `adb shell dumpsys deviceidle whitelist` shows whether the app is exempt.

### Step 7: Test on a device

Replace the package name, then run each of these and watch the service recover:

```bash
adb shell dumpsys activity services com.example.app
adb shell am send-trim-memory com.example.app RUNNING_CRITICAL
adb shell dumpsys deviceidle force-idle
adb shell dumpsys deviceidle unforce
```

Look for `isForeground=true` in the first output. `adb shell cat /proc/$(adb shell pidof com.example.app)/oom_score_adj` shows how likely the system is to stop the process: a working foreground service has a low number, such as 200 or less, and a cached app 900 or more. To simulate a kill by the system, send the app to the background and use `adb shell am kill com.example.app`. A foreground service may protect the process from this, so on a debug build use `adb shell run-as com.example.app kill <pid>`. Do not use `am force-stop` for this test: it also blocks the restart, as the user's own "Force stop" does.

Finally, use other heavy apps for several hours, for example 4K video, and check again.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It kept running during my test" | Low-memory kills often happen hours later, with other apps open. |
| "`START_STICKY` is enough" | The restart arrives with a null intent. Without saved state the service comes back useless. |
| "A battery exemption will fix it" | It does not prevent low-memory kills or start-time crashes. |

## Red Flags

- A foreground service without a type
- `onStartCommand()` that assumes the intent is not null
- Slow work before `startForeground()`
- An endless restart loop that ignores `onRevoke()`

## Verification

- [ ] The service starts on the lowest and highest supported Android versions
- [ ] It returns, with the right configuration, after its process is killed
- [ ] It returns after a reboot and an app update, if the user left it on
- [ ] It stays off after the user turns it off
- [ ] It survived several hours of real use on a low-memory device, or this is reported as not tested
