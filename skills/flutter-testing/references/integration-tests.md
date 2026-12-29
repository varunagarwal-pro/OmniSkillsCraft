# Integration tests

## Set up

```bash
flutter pub add "dev:integration_test:{\"sdk\":\"flutter\"}"
```

The quoting differs between shells. If the command fails, add this to `dev_dependencies` in `pubspec.yaml`:

```yaml
  integration_test:
    sdk: flutter
```

## Write the test

```dart
// integration_test/app_test.dart
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:my_app/main.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('the counter increases', (tester) async {
    await tester.pumpWidget(const MyApp());
    expect(find.text('0'), findsOneWidget);

    await tester.tap(find.byKey(const ValueKey('increment')));
    await tester.pumpAndSettle();

    expect(find.text('1'), findsOneWidget);
  });
}
```

## Run

| Target | Command |
|---|---|
| Android, iOS or desktop | `flutter test integration_test/app_test.dart -d <device-id>` |
| Chrome | Start `chromedriver --port=4444`, then `flutter drive --driver=test_driver/integration_test.dart --target=integration_test/app_test.dart -d chrome` |
| Browser without a window | As for Chrome, with `-d web-server` |

`flutter drive` needs this file:

```dart
// test_driver/integration_test.dart
import 'package:integration_test/integration_test_driver.dart';

Future<void> main() => integrationDriver();
```

## Firebase Test Lab (Android)

The project first needs an instrumentation test class, as described in the `integration_test` documentation. Then, from the `android` folder:

```bash
flutter build apk --debug
./gradlew app:assembleAndroidTest
./gradlew app:assembleDebug -Ptarget=integration_test/app_test.dart
```

Upload the app APK and the test APK. Running on real devices may cost money, so ask the user first.

## Measure performance

Wrap the action in the test:

```dart
final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();

await binding.traceAction(
  () async => tester.fling(find.byType(ListView), const Offset(0, -500), 5000),
  reportKey: 'scrolling_timeline',
);
```

Write the result from a separate driver:

```dart
// test_driver/perf_driver.dart
import 'package:flutter_driver/flutter_driver.dart' as driver;
import 'package:integration_test/integration_test_driver.dart';

Future<void> main() => integrationDriver(
      responseDataCallback: (data) async {
        if (data == null) return;
        final timeline = driver.Timeline.fromJson(
          data['scrolling_timeline'] as Map<String, dynamic>,
        );
        await driver.TimelineSummary.summarize(timeline)
            .writeTimelineToFile('scrolling_timeline', pretty: true, includeSummary: true);
      },
    );
```

Run it with `flutter drive --profile` on a real device. Debug builds and emulators do not give useful timings.

## Older flutter_driver tests

Tests built on `flutter_driver` use `driver.tap()` and `driver.waitFor()`, and need `enableFlutterDriverExtension()` in a separate entry point. Never call it in the app's production `main()`, and do not combine it with `IntegrationTestWidgetsFlutterBinding`. Write new tests with `integration_test`.

## Problems

| Symptom | Fix |
|---|---|
| `pumpAndSettle timed out` | An animation never ends. Use `pump` with a duration |
| Widget not found | It is not built yet. Scroll to it, or wait for the data |
| Passes locally, fails in continuous integration | Look for dependence on screen size, language, animation speed or test order |
