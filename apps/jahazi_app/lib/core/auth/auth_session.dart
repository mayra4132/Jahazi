import 'package:jahazi_app/core/storage/secure_token_storage.dart';

class AuthSession {
  AuthSession({
    SecureTokenStorage? tokenStorage,
    String? accessToken,
  })  : _tokenStorage = tokenStorage ?? SecureTokenStorage(),
        _accessToken = accessToken;

  final SecureTokenStorage _tokenStorage;
  String? _accessToken;

  String? get accessToken => _accessToken;

  bool get isAuthenticated =>
      _accessToken != null && _accessToken!.trim().isNotEmpty;

  Map<String, String> get authorizationHeaders {
    if (!isAuthenticated) {
      return const <String, String>{};
    }

    return <String, String>{
      'Authorization': 'Bearer $_accessToken',
    };
  }

  Future<void> restore() async {
    _accessToken = await _tokenStorage.readAccessToken();
  }

  Future<void> setAccessToken(String token) async {
    _accessToken = token;
    await _tokenStorage.saveAccessToken(token);
  }

  Future<void> clear() async {
    _accessToken = null;
    await _tokenStorage.deleteAccessToken();
  }
}
