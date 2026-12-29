---
name: flutter-ui-development
description: "Builds responsive Flutter interfaces for phones, tablets, desktop and web, and creates widget previews for working on components in isolation. Use when designing or changing a Flutter screen or widget, supporting large or resizable windows, keyboard and mouse input, or adding @Preview annotations to a widget or design system."
---

# Flutter UI Development

## Overview

Lay out for the space available, not for the device. The same app can run in a resized window, in split screen, or on a foldable phone that changes size while in use.

## When to Use

- Building or changing a screen or reusable widget
- Adapting an app to tablets, desktop, web or foldables
- Previewing widgets without running the whole app

**When NOT to use:**

- Fixing an overflow or layout exception: use `flutter-debugging`
- Android TV and Fire TV screens: also use `android-tv-development`
- General visual quality and accessibility: also use `frontend-ui-engineering` and `accessibility-engineering`

## The Process

### Step 1: Reuse what exists

Check the project's theme, shared widgets and breakpoints. Take colours, spacing and text styles from the theme. Match its imports too: some projects import `package:flutter/material.dart`, and newer ones use the separate `material_ui` package.

### Step 2: Measure the right space

| Question | Use |
|---|---|
| How much space does this widget have? | `LayoutBuilder` and `constraints.maxWidth` |
| How large is the app window? | `MediaQuery.sizeOf(context)` |
| Which areas are covered by system bars or a cutout? | `SafeArea` |

Do not choose a layout from the device type or the orientation. Neither tells you the size of the window.

### Step 3: Switch layouts at a breakpoint

```dart
class AdaptiveLayout extends StatelessWidget {
  const AdaptiveLayout({super.key, required this.navigation, required this.content});

  static const _wideBreakpoint = 600.0;

  final Widget navigation;
  final Widget content;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        if (constraints.maxWidth < _wideBreakpoint) return content;
        return Row(
          children: [
            SizedBox(width: 250, child: navigation),
            const VerticalDivider(width: 1),
            Expanded(child: content),
          ],
        );
      },
    );
  }
}
```

On a narrow window, offer the same destinations another way, such as a bottom navigation bar.

### Step 4: Control how content grows

- `Expanded` fills the remaining space. `Flexible` lets a child be smaller than its share.
- Limit long text and forms: `Center` around a `ConstrainedBox` with `maxWidth` of about 600 to 800.
- On wide windows, use `GridView.builder` with `SliverGridDelegateWithMaxCrossAxisExtent`, so the number of columns follows the width.
- Use the `.builder` constructors for long lists. They build only the visible items.

### Step 5: Support every input method

- Make touch targets at least 48 by 48 logical pixels.
- Make every action reachable by keyboard, with visible focus. Add hover states for a mouse.
- Let text grow with the user's font size. Do not put text in a box of fixed height.
- Do not lock the orientation. It causes black borders on foldables and large screens.

### Step 6: Preview the widget

Add a preview for each important state: normal, empty, long text, dark theme and large text. See [widget previews](references/widget-previews.md). Previews need a recent Flutter version. If the project's version has none, check the running app instead.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It looks right on my phone" | Check a narrow window, a wide one and large text. |
| "Tablets are in landscape, so check the orientation" | Split screen makes a landscape tablet narrow. Check the width. |
| "The preview looks right, so it is tested" | A preview shows appearance. It does not check behaviour. |

## Red Flags

- Fixed widths or heights around text
- Layout chosen by device type or orientation
- Colours and text sizes written directly in widgets
- A `ListView` with hundreds of children built at once
- A preview that needs a live service

## Verification

- [ ] Checked at about 360, 700 and 1200 logical pixels wide, with no overflow
- [ ] Checked with text at 200%
- [ ] Checked in light and dark themes
- [ ] Every action works by keyboard
- [ ] Widget tests cover the behaviour (`flutter-testing`)
