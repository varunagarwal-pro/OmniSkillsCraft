# Mocking with Mockito

## Set up

```bash
dart pub add dev:mockito dev:build_runner
```

Use `flutter pub add` in a Flutter project.

## Make the class testable

```dart
import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiService {
  ApiService(this.client);

  final http.Client client;

  Future<String> fetchData(Uri uri) async {
    final response = await client.get(uri);
    if (response.statusCode != 200) {
      throw Exception('Failed to load data: ${response.statusCode}');
    }
    final body = jsonDecode(response.body) as Map<String, dynamic>;
    return body['data'] as String;
  }
}
```

## Generate and use the mock

```dart
import 'package:http/http.dart' as http;
import 'package:mockito/annotations.dart';
import 'package:mockito/mockito.dart';
import 'package:my_app/api_service.dart';
import 'package:test/test.dart';

@GenerateNiceMocks([MockSpec<http.Client>()])
import 'api_service_test.mocks.dart';

void main() {
  late MockClient client;
  late ApiService service;
  final uri = Uri.parse('https://api.example.com/data');

  setUp(() {
    client = MockClient();
    service = ApiService(client);
  });

  test('returns the data field on success', () async {
    when(client.get(any))
        .thenAnswer((_) async => http.Response('{"data": "ok"}', 200));

    expect(await service.fetchData(uri), 'ok');
    verify(client.get(uri)).called(1);
  });

  test('throws when the request fails', () async {
    when(client.get(any))
        .thenAnswer((_) async => http.Response('Not found', 404));

    await expectLater(service.fetchData(uri), throwsException);
  });
}
```

Generate the file with:

```bash
dart run build_runner build
```

## Rules

- Prefer `@GenerateNiceMocks` to `@GenerateMocks`. A nice mock returns a simple default for a call you did not stub.
- Use `thenAnswer` for a `Future` or `Stream`, and `thenReturn` for a plain value.
- Match arguments with `any`, `anyNamed('name')` or `captureAny`.
- Verify an interaction only when the interaction is the behaviour under test.

## Problems

| Symptom | Cause and fix |
|---|---|
| `ArgumentError` when stubbing | `thenReturn` was used for a `Future` or `Stream`. Use `thenAnswer`. |
| `MissingStubError` | The call was not stubbed. Stub it, or use `@GenerateNiceMocks`. |
| The `.mocks.dart` import cannot be found | Its name must be the test file's name plus `.mocks.dart`. Run the generator again. |
| A stub is ignored | The arguments do not match. Compare them, or use a matcher. |
