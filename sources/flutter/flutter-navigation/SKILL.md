---
name: flutter-navigation
description: "Sets up URL-based navigation in Flutter with go_router: routes, parameters, redirects, tab bars that keep their state, and deep links on Android, iOS and web. Use when adding screens or a bottom navigation bar, protecting routes behind sign-in, opening the app from a link, or fixing back-button and deep-link behaviour."
---

# Flutter Navigation

## Overview

Give every screen a URL and declare all routes in one place. Deep links, browser history, restored state and tests then use the same path through the app.

## When to Use

- Adding navigation to a new app, or screens to an existing one
- Building tabs that each keep their own history
- Redirecting users who are not signed in
- Opening the app from a web link

**When NOT to use:** dialogs and small temporary panels. They do not need a route unless a link must open them.

## The Process

### Step 1: Check the existing router

If the app already uses a routing package, extend it. Otherwise run `flutter pub add go_router`.

### Step 2: Design the paths

List every screen with its path before writing code, for example `/`, `/orders`, `/orders/:id`. Paths become public once links to them exist, so changing them later breaks those links.

### Step 3: Declare the routes

```dart
final router = GoRouter(
  initialLocation: '/',
  redirect: (context, state) {
    final signedIn = authNotifier.isSignedIn;
    final atSignIn = state.matchedLocation == '/sign-in';
    if (!signedIn && !atSignIn) {
      // A deep link can arrive with scheme and host. Keep only the part inside the app.
      final here = Uri(path: state.uri.path, query: state.uri.hasQuery ? state.uri.query : null);
      return Uri(path: '/sign-in', queryParameters: {'from': here.toString()}).toString();
    }
    if (signedIn && atSignIn) {
      final from = state.uri.queryParameters['from'];
      // Accept only paths inside the app.
      return from != null && from.startsWith('/') && !from.startsWith('//') ? from : '/';
    }
    return null;
  },
  refreshListenable: authNotifier,
  errorBuilder: (context, state) => NotFoundScreen(uri: state.uri),
  routes: [
    GoRoute(path: '/sign-in', builder: (context, state) => const SignInScreen()),
    GoRoute(
      path: '/',
      builder: (context, state) => const HomeScreen(),
      routes: [
        GoRoute(
          path: 'orders/:id',
          name: 'order',
          builder: (context, state) => OrderScreen(id: state.pathParameters['id']!),
        ),
      ],
    ),
  ],
);
```

Create the router once, outside any `build` method, and pass it to `MaterialApp.router(routerConfig: router)`.

### Step 4: Navigate

| Call | Effect |
|---|---|
| `context.go('/orders/1')` | Go to the location, with the history its route defines |
| `context.push('/orders/1')` | Put the screen on top of the current one |
| `context.goNamed('order', pathParameters: {'id': '1'})` | Go by route name |
| `context.pop()` | Return to the previous screen |

Pass an identifier and load the object on the new screen. An object passed through `extra` is missing when the screen is opened from a link.

### Step 5: Add tabs that keep their state

Use `StatefulShellRoute.indexedStack` with one `StatefulShellBranch` per tab. See [tabs and deep links](references/tabs-and-deep-links.md).

### Step 6: Connect deep links

Each platform needs app configuration and a verification file on your web domain. See [tabs and deep links](references/tabs-and-deep-links.md). For web addresses without `#`, call `usePathUrlStrategy()` from `flutter_web_plugins` before `runApp`, and configure the web server to return `index.html` for unknown paths.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Deep links can come later" | Path structure is expensive to change once links are shared. |
| "I'll use `Navigator.push` just here" | That screen has no address, so links, refresh and restored state skip it. |
| "Hiding the button protects the page" | A link opens the page directly. Protect it in `redirect`, and on the server. |

## Red Flags

- A `GoRouter` created inside `build`
- Whole objects passed between screens through `extra`
- A path parameter used without checking its format
- `Navigator.push` for full screens beside the router

## Verification

- [ ] Every screen opens directly from its URL
- [ ] The back button returns to the expected screen
- [ ] An unknown path shows the not-found screen
- [ ] A signed-out user is redirected, and reaches the requested page after signing in
- [ ] Deep links were tested on a device or emulator with the app closed and with it open
