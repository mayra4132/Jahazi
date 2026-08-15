abstract final class AppConfig {
  // Override at launch with:
  // --dart-define=JAHAZI_API_BASE_URL=http://127.0.0.1:8000
  static const String apiBaseUrl = String.fromEnvironment(
    'JAHAZI_API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000',
  );
}
