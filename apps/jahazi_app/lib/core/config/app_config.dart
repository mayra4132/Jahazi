abstract final class AppConfig {
  static const String apiBaseUrl = String.fromEnvironment(
    'JAHAZI_API_BASE_URL',
    defaultValue: 'http://localhost:8000',
  );
}

