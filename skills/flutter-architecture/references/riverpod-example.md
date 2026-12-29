# Layered feature with Riverpod

The same structure works with other state libraries. Only the view model and provider parts change.

```dart
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

// Domain model
class User {
  const User({required this.id, required this.name});
  final String id;
  final String name;
}

// Service: talks to the API and returns API models
class UserApiModel {
  const UserApiModel({required this.id, required this.fullName});
  final String id;
  final String fullName;
}

abstract interface class UserApi {
  Future<UserApiModel> fetchUser(String id);
}

// Repository: owns the data and returns domain models
class UserRepository {
  UserRepository(this._api);

  final UserApi _api;
  final _cache = <String, User>{};

  Future<User> getUser(String id, {bool refresh = false}) async {
    final cached = _cache[id];
    if (cached != null && !refresh) return cached;

    final model = await _api.fetchUser(id);
    return _cache[id] = User(id: model.id, name: model.fullName);
  }

  void clear() => _cache.clear(); // Call this on sign-out.
}

final userRepositoryProvider = Provider<UserRepository>(
  (ref) => throw UnimplementedError('Override this provider at startup'),
);

// View model: immutable state, one variant for each situation
sealed class ProfileState {
  const ProfileState();
}

class ProfileInitial extends ProfileState {
  const ProfileInitial();
}

class ProfileLoading extends ProfileState {
  const ProfileLoading();
}

class ProfileLoaded extends ProfileState {
  const ProfileLoaded(this.user);
  final User user;
}

class ProfileFailed extends ProfileState {
  const ProfileFailed(this.message);
  final String message;
}

// One notifier for each user, so that one profile can never appear under another ID
class ProfileNotifier extends Notifier<ProfileState> {
  ProfileNotifier(this.userId);
  final String userId;

  @override
  ProfileState build() => const ProfileInitial();

  Future<void> load({bool refresh = false}) async {
    state = const ProfileLoading();
    try {
      final user = await ref.read(userRepositoryProvider).getUser(userId, refresh: refresh);
      if (!ref.mounted) return;
      state = ProfileLoaded(user);
    } on Exception {
      if (!ref.mounted) return;
      state = const ProfileFailed('The profile could not be loaded.');
    }
  }
}

final profileProvider =
    NotifierProvider.family<ProfileNotifier, ProfileState, String>(ProfileNotifier.new);

// View: shows the state and forwards actions
class ProfileView extends ConsumerWidget {
  const ProfileView({super.key, required this.userId});

  final String userId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    void load({bool refresh = false}) =>
        ref.read(profileProvider(userId).notifier).load(refresh: refresh);

    return switch (ref.watch(profileProvider(userId))) {
      ProfileInitial() =>
        Center(child: FilledButton(onPressed: load, child: const Text('Load profile'))),
      ProfileLoading() => const Center(child: CircularProgressIndicator()),
      ProfileFailed(:final message) => Column(
          children: [
            Text(message),
            FilledButton(onPressed: load, child: const Text('Try again')),
          ],
        ),
      ProfileLoaded(:final user) => Column(
          children: [
            Text(user.name),
            FilledButton(
              onPressed: () => load(refresh: true),
              child: const Text('Refresh'),
            ),
          ],
        ),
    };
  }
}
```

This is Riverpod 3 syntax. In Riverpod 2, extend `FamilyNotifier`; there is no `ref.mounted`. On sign-out, clear the repository and invalidate `profileProvider`.

## Test the view model without widgets

```dart
test('shows an error when the repository fails', () async {
  final container = ProviderContainer(
    overrides: [userRepositoryProvider.overrideWithValue(UserRepository(FailingApi()))],
  );
  addTearDown(container.dispose);

  await container.read(profileProvider('1').notifier).load();

  expect(container.read(profileProvider('1')), isA<ProfileFailed>());
});
```

`FailingApi` is a small fake that implements `UserApi` and throws an `Exception`.
