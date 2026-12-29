---
name: flutter-localization
description: "Adds and maintains translations in Flutter apps with ARB files, gen-l10n, plurals, placeholders and right-to-left layouts. Use when making a Flutter app multilingual, adding a language or translated string, formatting dates and numbers by locale, or fixing errors from flutter gen-l10n, flutter_gen or synthetic-package."
---

# Flutter Localization

## Overview

Keep every sentence the user sees in ARB files and let Flutter generate typed code from them. Translate whole sentences, never fragments joined in code, because word order differs between languages.

## When to Use

- Setting up translations in an app
- Adding a language or a string
- Handling plurals, choices, dates, numbers or currency
- Migrating from `package:flutter_gen`

**When NOT to use:** log messages and developer errors. Leave those in one language.

## The Process

### Step 1: Set up

```bash
flutter pub add flutter_localizations --sdk=flutter
flutter pub add intl:any
```

`any` is right here: `flutter_localizations` fixes the version of `intl`.

In `pubspec.yaml`:

```yaml
flutter:
  generate: true
```

In `l10n.yaml`, at the project root:

```yaml
arb-dir: lib/l10n
template-arb-file: app_en.arb
output-localization-file: app_localizations.dart
```

Do not set `synthetic-package`. Flutter has removed the generated `flutter_gen` package, and the code is now written into your source folder. If the project imports `package:flutter_gen/gen_l10n/...`, change it to the file in `lib/l10n`.

### Step 2: Connect the app

```dart
import 'l10n/app_localizations.dart';

MaterialApp(
  onGenerateTitle: (context) => AppLocalizations.of(context)!.appTitle,
  localizationsDelegates: AppLocalizations.localizationsDelegates,
  supportedLocales: AppLocalizations.supportedLocales,
  home: const HomeScreen(),
);
```

The generated lists follow your ARB files, so a new language needs no change here. On iOS, also add each language to `CFBundleLocalizations` in `Info.plist`.

If the project uses the separate `material_ui` package, take the Material delegates from that package instead, as its documentation describes.

### Step 3: Add strings

Add the string and its description to the template file, then the translation to every other ARB file:

```json
{
  "@@locale": "en",
  "greeting": "Hello {userName}",
  "@greeting": {
    "description": "Greeting at the top of the home screen",
    "placeholders": { "userName": { "type": "String", "example": "Sam" } }
  },
  "itemCount": "{count, plural, =0{No items} =1{1 item} other{{count} items}}",
  "@itemCount": {
    "description": "Number of items in the basket",
    "placeholders": { "count": { "type": "int" } }
  },
  "dueDate": "Due {date}",
  "@dueDate": {
    "description": "When a task is due",
    "placeholders": { "date": { "type": "DateTime", "format": "yMMMd" } }
  }
}
```

- `other` is required in every `plural` and `select`.
- Languages have different plural forms. Translators may need `few` or `many` where English has none.
- The description tells the translator where the text appears. Always write it.
- For a literal `{` or `}`, set `use-escaping: true` in `l10n.yaml` and wrap the character in single quotes.

### Step 4: Generate and use

```bash
flutter gen-l10n
```

```dart
Text(AppLocalizations.of(context)!.itemCount(items.length))
```

Building the app also runs the generator. If it fails, look for a missing comma or a placeholder that differs between files.

### Step 5: Check the layout

Translated text is often a third longer than English. Use flexible layouts, and `EdgeInsetsDirectional` and `start`/`end` instead of left and right, so that right-to-left languages work.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "I'll join two strings for the plural" | It breaks in most languages. Use `plural`. |
| "It is one label, I'll translate it later" | It ships in English in every language. |
| "Machine translation is good enough to ship" | Short labels need context. Mark unreviewed text and tell the user. |

## Red Flags

- User-visible text written directly in a widget
- An ARB key missing from one language
- Dates or prices formatted by hand
- An import from `package:flutter_gen`

## Verification

- [ ] `flutter gen-l10n` succeeds
- [ ] Every language has every key. Set `untranslated-messages-file` in `l10n.yaml` to get a list of gaps
- [ ] Plurals were checked with 0, 1, 2 and a large number
- [ ] Screens were checked in the longest language and in a right-to-left one, if supported
- [ ] Unreviewed translations are reported to the user
