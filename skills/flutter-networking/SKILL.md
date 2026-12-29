---
name: flutter-networking
description: "Connects Flutter apps to HTTP APIs with typed models, timeouts, error handling and JSON parsing that does not freeze the interface. Use when calling a REST API from Flutter or Dart, writing fromJson and toJson, handling failed or slow requests, setting network permissions, or when loading data makes the app stutter."
---

# Flutter Networking

## Overview

Treat every response as untrusted and every request as something that can fail or hang. Check the status, validate the structure, set a time limit, and turn each failure into a state the user can see.

## When to Use

- Reading from or writing to an HTTP API
- Writing model classes with `fromJson` and `toJson`
- Fixing stutter while large responses load
- Diagnosing requests that work in debug but fail in release

**When NOT to use:** designing the API itself. Use `api-and-interface-design`.

## The Process

### Step 1: Use the project's client

Keep the package already in use, such as `http` or `dio`. For a new project run `flutter pub add http`. Pass the client in through the constructor so that tests can replace it.

### Step 2: Allow network access

| Platform | Setting |
|---|---|
| Android | `<uses-permission android:name="android.permission.INTERNET" />` in `android/app/src/main/AndroidManifest.xml`. Debug builds add it for you; release builds do not |
| macOS | `com.apple.security.network.client` set to `true` in both `DebugProfile.entitlements` and `Release.entitlements` |
| Web | The server must allow your site through CORS |

### Step 3: Write the model

```dart
class User {
  const User({required this.id, required this.name});

  factory User.fromJson(Object? json) => switch (json) {
        {'id': final int id, 'name': final String name} => User(id: id, name: name),
        _ => throw const FormatException('Unexpected user format'),
      };

  final int id;
  final String name;

  Map<String, dynamic> toJson() => {'id': id, 'name': name};
}
```

If the project generates its models, for example with `json_serializable`, do that instead.

### Step 4: Make the request

```dart
import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiException implements Exception {
  const ApiException(this.statusCode);
  final int statusCode;

  @override
  String toString() => 'Request failed with status $statusCode';
}

class UserService {
  UserService(this._client, this._baseUrl);

  final http.Client _client;
  final Uri _baseUrl;

  Future<User> fetchUser(int id) async {
    final response = await _client
        .get(_baseUrl.resolve('users/$id'), headers: {'Accept': 'application/json'})
        .timeout(const Duration(seconds: 10));

    if (response.statusCode != 200) throw ApiException(response.statusCode);
    return User.fromJson(jsonDecode(response.body));
  }
}
```

With `http` older than 1.4.0, use `jsonDecode(utf8.decode(response.bodyBytes))`. Those versions garble accents when the server names no character set.

End the base address with `/`, or `resolve` replaces its last segment.

| Request | Usual success codes | Notes |
|---|---|---|
| GET | 200 | Build queries with `uri.replace(queryParameters: ...)` |
| POST | 201, 200 | Send `Content-Type: application/json; charset=UTF-8` and a `jsonEncode` body |
| PUT, PATCH | 200, 204 | As for POST |
| DELETE | 204, 200 | The body may be empty. Do not parse it |

Throw on failure. Returning `null` hides the error and often leaves a spinner on screen for ever.

### Step 5: Parse large responses in the background

Small responses are faster to parse directly. If profiling shows that parsing takes longer than a frame (about 16 ms), move it:

```dart
List<User> _parseUsers(String body) =>
    (jsonDecode(body) as List<dynamic>).map(User.fromJson).toList();

final users = await compute(_parseUsers, response.body);
```

Use a top-level or static function. A closure may capture objects that cannot be sent to another isolate. On the web, `compute` runs on the main thread, so request smaller pages there.

### Step 6: Show every outcome

Handle loading, data, empty, error and timeout, with a way to try again. Start the request in the view model, or once in `initState`. Creating the `Future` inside `build` sends the request again on every rebuild.

### Step 7: Retry with care

Retry only requests that are safe to repeat, with an increasing delay and a limit. Do not retry 4xx responses, except 408 and 429 after the delay the server asks for.

## Security

- Use HTTPS. Do not disable certificate checks, even for a test.
- Keep tokens in secure storage, and never in source code or logs. Anything built into an app can be extracted from it.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "The server always sends that field" | Until it changes. Validate, and fail with a useful message. |
| "The network is reliable enough" | Phones lose their connection in lifts. Set a timeout. |
| "It works in debug" | Check that the release manifest allows internet access. |

## Red Flags

- A request without a timeout
- `null` or an empty list returned on failure
- `dynamic` values reaching widgets
- A `Future` created inside `build`
- An API key in the source

## Verification

- [ ] Tests cover success, a non-success status, a timeout and malformed JSON
- [ ] The error state appears with the network turned off
- [ ] A release build can reach the API
- [ ] No token appears in the source or logs
