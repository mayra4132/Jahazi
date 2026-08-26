class AuthSession {
  const AuthSession({
    this.accessToken,
  });

  final String? accessToken;

  bool get isAuthenticated =>
      accessToken != null && accessToken!.trim().isNotEmpty;

  Map<String, String> get authorizationHeaders {
    if (!isAuthenticated) {
      return const <String, String>{};
    }

    return <String, String>{
      'Authorization': 'Bearer $accessToken',
    };
  }

  AuthSession copyWith({
    String? accessToken,
  }) {
    return AuthSession(
      accessToken: accessToken ?? this.accessToken,
    );
  }
}
