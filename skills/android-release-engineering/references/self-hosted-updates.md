# Self-hosted updates

For an app that checks a manifest on your own server and offers the new APK.

## Create the manifest

```bash
python scripts/make_manifest.py app-release.apk --name 2.4.0 --code 58 --url https://downloads.example.com/app-2.4.0.apk --notes "Fixes sign-in" --out update.json
```

The script records the size and SHA-256 of the exact file you give it. If the installed app expects different field names, adapt the output to the format it already reads. Old versions of the app cannot learn a new one.

## Publish in a safe order

1. Upload the APK under a name that contains its version. Never replace an APK in place: a device may be halfway through downloading it.
2. Download it from the public address and compare the SHA-256 with the manifest.
3. Upload the manifest under a temporary name and rename it into place, so that no device reads half a file.
4. If there is a CDN, purge the manifest only. Keep its cache time short.
5. Check the update on a device that has the previous version.

Keep the previous APK online.

For several variants, verify every immutable APK and manifest first, then switch a single aggregate index or release alias. Keep the prior index and artifacts for rollback. If existing clients need separate live manifests, use a transaction in the serving layer that makes all pointer changes visible together and can restore the previous set. A separate rename per variant cannot provide that guarantee. Keep the old release live if there is no coordinated switch.

## Rules for the app

- Download over HTTPS only.
- Check the SHA-256 before starting the installation.
- Offer the update only when the manifest's version code is higher than the installed one.
- Installing APKs needs the `REQUEST_INSTALL_PACKAGES` permission and the user's consent. App stores restrict apps that update themselves, so keep this code out of store builds.

## If a bad version was published

Android does not install a lower version code over a higher one. Point the manifest back to the previous release to stop more devices taking the bad one. Then publish a corrected build with a higher version code.
