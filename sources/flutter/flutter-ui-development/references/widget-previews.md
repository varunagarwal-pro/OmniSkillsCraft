# Widget previews

The previewer renders widgets in a browser environment, separately from the app. The API is still developing, so check the documentation for the project's Flutter version if a name below does not compile.

## Start

- **Editor:** in a recent Flutter plug-in for VS Code, Android Studio or IntelliJ, open the "Flutter Widget Preview" tab.
- **Command line:** run `flutter widget-preview start` in the project folder.

## Add a preview

```dart
import 'package:flutter/material.dart';
import 'package:flutter/widget_previews.dart';

@Preview(name: 'Submit button', group: 'Buttons')
Widget submitButtonPreview() {
  return FilledButton(onPressed: () {}, child: const Text('Submit'));
}
```

`@Preview` works on a top-level function, a static method, or a public widget constructor with no required arguments. Repeat the annotation to show several variants.

| Parameter | Purpose |
|---|---|
| `name`, `group` | Label and grouping |
| `size` | Limits for a widget that has none of its own |
| `textScaleFactor` | Larger or smaller text |
| `brightness`, `theme` | Light, dark or custom theme |
| `wrapper` | A function that adds parent widgets or test state |
| `localizations` | Language set-up |

## Preview light and dark together

```dart
final class BrightnessPreview extends MultiPreview {
  const BrightnessPreview();

  @override
  List<Preview> get previews => const [
        Preview(name: 'Light', brightness: Brightness.light),
        Preview(name: 'Dark', brightness: Brightness.dark),
      ];
}

@BrightnessPreview()
Widget cardPreview() {
  return const Card(child: Padding(padding: EdgeInsets.all(8), child: Text('Content')));
}
```

## Limits

- Calling `dart:io`, `dart:ffi` or a native plug-in throws an error here, also when a package you import does it. Pass such services in, and supply a fake in the preview.
- Values given to the annotation must be public and constant.
- Load assets by package path: `packages/my_app/assets/logo.png`.
- After changing global or static state, restart the previewer. A hot reload is not enough.
- The previewer keeps its build in `.widget_preview/`. Do not commit that folder.
