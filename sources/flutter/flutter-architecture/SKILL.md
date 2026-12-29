---
name: flutter-architecture
description: "Structures Flutter apps into UI, domain and data layers with view models, repositories and immutable state. Use when starting a Flutter app, adding a feature that needs data or shared state, deciding where code belongs, introducing Riverpod or another state library, or untangling widgets that call APIs directly."
---

# Flutter Architecture

## Overview

Widgets show state. View models decide what the state is. Repositories own the data. When each layer talks only to the one below it, features can be tested without a screen and data sources can change without touching the interface.

## When to Use

- Starting a Flutter app or adding a feature with its own data
- Deciding where a piece of logic belongs
- Refactoring widgets that call an API or database directly

**When NOT to use:** layout and appearance (`flutter-ui-development`), routes (`flutter-navigation`), or language-neutral design of module boundaries (`codebase-design`).

## The Layers

| Layer | Contains | May use | Must not |
|---|---|---|---|
| View | Widgets, animation, simple navigation | View model | Fetch data or hold business rules |
| View model | Screen state and user actions | Repositories, use cases | Import widgets or use `BuildContext` |
| Use case (optional) | Rules shared by several view models | Repositories | Exist only to pass a call through |
| Repository | Domain models, caching, retries, offline data | Services | Return raw API objects |
| Service | One external API, database or plugin | Nothing above it | Hold state |

## The Process

### Step 1: Follow the existing project

Read one complete feature first. Keep the state library already in use, such as Riverpod, Bloc or `ChangeNotifier`. Do not add a second one. For a new project, agree the choice with the user.

### Step 2: Choose the location

```text
lib/
├── data/
│   ├── models/          # API models
│   ├── repositories/
│   └── services/
├── domain/
│   ├── models/          # Models used by the app
│   └── use_cases/       # Only when needed
└── ui/
    ├── core/            # Shared widgets and themes
    └── features/
        └── profile/
            ├── view_models/
            └── views/
```

### Step 3: Build from the data upwards

1. Define the immutable domain model.
2. Write the service that calls the external API.
3. Write the repository. Convert API models to domain models here.
4. Add a use case only if several view models share the rule, or it combines repositories.
5. Write the view model with explicit loading, data and error states.
6. Write the view.

See the [complete Riverpod example](references/riverpod-example.md).

### Step 4: Manage state safely

- State objects are immutable. Replace them; never change them in place.
- Only the view model assigns its own state. In a Riverpod `Notifier`, `state = ...` inside the class is correct. Assigning it from a widget is not.
- Every failure reaches the user as an error state. Do not swallow it.
- After an `await`, check that the view model or widget still exists (`ref.mounted` in Riverpod 3, `context.mounted` in widgets).

### Step 5: Decide how caching ends

Before adding a cache, answer three questions: what is the key, when does an entry expire, and what clears it? Clear user data when the user signs out.

### Step 6: Keep the interface responsive

Move long processor-bound work, such as parsing very large responses or processing images, into `Isolate.run()` or `compute()`. Waiting for the network does not block the interface and needs no isolate.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It is one small API call, the widget can make it" | The next developer copies the pattern. Small shortcuts become the architecture. |
| "Every feature needs a use case" | A use case that only passes a call through is noise. |
| "The cache is simple, it never needs clearing" | The next user to sign in sees the previous user's data. |

## Red Flags

- A widget imports an HTTP client or database package
- A view model imports a widget library
- API models used in the interface
- Errors caught and dropped, leaving an endless spinner
- Two state libraries in one app

## Verification

- [ ] The view model is tested with a fake repository and no widgets
- [ ] The repository is tested for success, failure and cached data
- [ ] Loading, empty, error and data states all appear on screen
- [ ] `flutter analyze` reports no issues
- [ ] No layer imports from a layer above it
