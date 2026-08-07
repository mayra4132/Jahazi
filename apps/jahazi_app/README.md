# JAHAZI Flutter Application

One Flutter project targets the Android tourist application and Flutter web administration console.

- Navigation: `go_router`
- State management: Riverpod
- HTTP: `package:http`
- Design tokens: `lib/app/theme`

## First Setup

Install Flutter stable, then generate the standard platform files:

```text
flutter create --platforms=android,web --org tz.co.jahazi .
flutter pub get
```

The generated `pubspec.lock` must be committed after dependencies resolve successfully.

## Run

```text
flutter run --dart-define=JAHAZI_API_BASE_URL=http://localhost:8000
```

Use `http://10.0.2.2:8000` from an Android emulator when the API runs on the host machine.

