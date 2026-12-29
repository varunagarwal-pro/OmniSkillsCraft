# Tabs and deep links

## Tabs that keep their state

```dart
StatefulShellRoute.indexedStack(
  builder: (context, state, shell) => TabScaffold(shell: shell),
  branches: [
    StatefulShellBranch(
      routes: [GoRoute(path: '/home', builder: (context, state) => const HomeScreen())],
    ),
    StatefulShellBranch(
      routes: [GoRoute(path: '/settings', builder: (context, state) => const SettingsScreen())],
    ),
  ],
)
```

```dart
class TabScaffold extends StatelessWidget {
  const TabScaffold({super.key, required this.shell});

  final StatefulNavigationShell shell;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: shell,
      bottomNavigationBar: NavigationBar(
        selectedIndex: shell.currentIndex,
        // Tapping the current tab returns to its first screen.
        onDestinationSelected: (index) =>
            shell.goBranch(index, initialLocation: index == shell.currentIndex),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.settings), label: 'Settings'),
        ],
      ),
    );
  }
}
```

## Android App Links

1. In `AndroidManifest.xml`, inside the main activity:

   ```xml
   <intent-filter android:autoVerify="true">
       <action android:name="android.intent.action.VIEW" />
       <category android:name="android.intent.category.DEFAULT" />
       <category android:name="android.intent.category.BROWSABLE" />
       <data android:scheme="https" android:host="example.com" />
   </intent-filter>
   ```

2. Serve this at `https://example.com/.well-known/assetlinks.json`:

   ```json
   [{
     "relation": ["delegate_permission/common.handle_all_urls"],
     "target": {
       "namespace": "android_app",
       "package_name": "com.example.app",
       "sha256_cert_fingerprints": ["<SHA-256 of the release certificate>"]
     }
   }]
   ```

   With Play App Signing, use the fingerprint shown in the Play Console, not the one from your upload key.

3. Test:

   ```bash
   adb shell am start -a android.intent.action.VIEW -c android.intent.category.BROWSABLE -d "https://example.com/orders/1"
   adb shell pm get-app-links com.example.app
   ```

   The app must open without a choice dialog, and the second command must show `verified` for your domain. Do not add the package name to the first command: the app would then open even if the verification failed.

## iOS Universal Links

1. In `Runner.entitlements`:

   ```xml
   <key>com.apple.developer.associated-domains</key>
   <array>
     <string>applinks:example.com</string>
   </array>
   ```

2. Serve this at `https://example.com/.well-known/apple-app-site-association`, as JSON, without a file extension and without redirects:

   ```json
   {
     "applinks": {
       "details": [{
         "appIDs": ["TEAMID.com.example.app"],
         "components": [{ "/": "/orders/*" }]
       }]
     }
   }
   ```

3. Test on a simulator:

   ```bash
   xcrun simctl openurl booted https://example.com/orders/1
   ```

## Flutter's own link handler

Flutter 3.27 and newer handle deep links by default. Older ones need `FlutterDeepLinkingEnabled` set to `true` in `Info.plist` and the `flutter_deeplinking_enabled` metadata in the Android manifest. If a plug-in such as `app_links` handles links, set both to `false`, or the two will compete.
