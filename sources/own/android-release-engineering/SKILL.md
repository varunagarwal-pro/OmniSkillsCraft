---
name: android-release-engineering
description: "Takes an Android app from source to a signed, versioned, published APK: build checks, native library packaging, version bumps, signing, and update manifests for apps distributed outside an app store. Use when preparing or publishing an Android release, bumping versionCode or versionName, fixing Gradle or CI build failures, verifying an APK signature, or handling INSTALL_FAILED_UPDATE_INCOMPATIBLE."
---

# Android Release Engineering

## Overview

Users can install an update only if its version code is higher and its signing certificate is the same as before. Check both before publishing, because a mistake cannot be undone on devices that already took the update.

## When to Use

- Building a release locally or in continuous integration
- Changing the version of an Android app
- Configuring or checking release signing
- Publishing an APK that updates itself from your own server

**When NOT to use:** for staged rollouts and launch planning, use `shipping-and-launch`.

## The Process

### Step 1: Check the build configuration

- Repositories are declared once, in `settings.gradle`, in this order: `google()`, `mavenCentral()`, then any other the project really needs.
- The JDK in continuous integration matches the one the Android Gradle Plugin requires.
- The build works from a clean checkout. Local caches and SDK extras do not exist in continuous integration.
- The workflow caches the Gradle folder, and gives the finished APK the exact file name that the next step expects.
- Gradle files have no byte-order mark. If a build script fails on its first character, use `text-encoding-repair`.

### Step 2: Bump the version

Change every place that holds the version in one commit. With several variants or files, prepare all of them first: the commit that contains every new number is the point from which **all** artefacts are built, tagged and published. The bundled script finds the usual ones:

```bash
python scripts/bump_version.py --project <app root> --name 2.4.0 --code 58 --dry-run
python scripts/bump_version.py --project <app root> --name 2.4.0 --code 58
```

Keep the list of every place that holds the version (Gradle files, manifest, update metadata, store listing, documentation) in the project's release notes. After the bump, check all of them together before you build.

It updates `gradle.properties`, `app/build.gradle`, `app/build.gradle.kts` and `AndroidManifest.xml` where they contain a literal version, and refuses a code that is not higher than the current one. For unsupported syntax such as `versionCode.set(...)`, update the declaration by hand and verify the resolved variant version before building. Search for the old version too: README badges, workflow files and documentation may contain it. Add each such file with `--also <file>`. It replaces the old version **name** wherever it stands in that file, so read the listed lines in the dry run: a library or protocol may have the same number. A version **code** in such a file, for example "Build 57", you change by hand.

### Step 3: Build

```bash
./gradlew clean :app:assembleRelease
```

Use the project's own variant name if it has product flavours. On Windows, use `gradlew.bat`.

### Step 4: Check native libraries

Skip this step if the app has none. Otherwise list what was packaged:

```bash
python scripts/inspect_apk.py app/build/outputs/apk/release/app-release.apk
```

The script compares only the ABIs it finds, so check that every ABI you support is listed. Every library must exist for every one of them. For televisions and streaming sticks that normally means both `arm64-v8a` and `armeabi-v7a`. A library missing for one ABI crashes the app at start on those devices, with `UnsatisfiedLinkError` or `couldn't find "lib....so"` in the log.

### Step 5: Sign

Keep the keystore and its passwords out of the repository. `.gitignore` must contain:

```gitignore
*.jks
*.keystore
keystore.properties
```

| Where | How the build gets the values |
|---|---|
| Workstation | An untracked `keystore.properties`, loaded in `app/build.gradle` only if it exists |
| Continuous integration | Encrypted secrets: the keystore as Base64, the key alias and both passwords |

Never print these values. If a keystore was ever committed, removing the file is not enough: treat the key as exposed and tell the user.

### Step 6: Verify the signature

```bash
apksigner verify --verbose --print-certs app-release.apk
```

`apksigner` is in the Android SDK under `build-tools/<version>/`. Compare the SHA-256 certificate digest with the previous public release. If they differ, stop. Existing users would get `INSTALL_FAILED_UPDATE_INCOMPATIBLE` and could update only by uninstalling the app and losing its data.

A debug build for testing stops after Step 4: it needs no release signing, update test or publication.

### Step 7: Test the update

Install the previous public release on a device, then update it with `adb install -r`. Confirm that the app starts and keeps its data. A fresh install does not test this.

### Step 8: Publish

For a store, follow the store's process. For an app that updates from your own server, see [self-hosted updates](references/self-hosted-updates.md).

Publishing reaches real users. Show the version, certificate digest, file hash and target, and get the user's approval first.

**Publish as one transaction.** Upload each variant's APK and manifest under immutable versioned names. Download and verify every public APK, file hash, certificate and manifest before changing what devices read. Switch one aggregate manifest or one release alias for all variants. If clients require separate mutable pointers, use a storage or routing transaction that switches them together and can restore their previous values together. If neither switch is available, stage the files, keep the previous release live, and stop pending a coordinated publication path.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It builds on my machine" | Your machine has caches and tools that the build server does not. |
| "I'll commit the keystore so CI can sign" | A leaked signing key cannot be taken back. Use encrypted secrets. |
| "Only one file needs the new version" | When they disagree, devices refuse the update or offer it for ever. |
| "Skip the dry run, it is the same as last time" | A bad manifest reaches every device. |

## Red Flags

- A version code that is not higher than the last release
- A password or keystore in the repository or the build log
- A debug-signed or unsigned APK about to be published
- A manifest hash calculated before the final APK was built

## Verification

- [ ] A clean build passes
- [ ] Every version location shows the same new version
- [ ] Each native library exists for every supported ABI
- [ ] The certificate digest matches the previous release
- [ ] Updating from the previous release works on a device
- [ ] The published file was downloaded again and its hash matches
