import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:jahazi_app/core/auth/auth_session.dart';
import 'package:jahazi_app/core/config/app_config.dart';
import 'package:jahazi_app/core/errors/api_exception.dart';

class ApiClient {
  ApiClient({
    http.Client? client,
    AuthSession? authSession,
    this.timeout = const Duration(seconds: 15),
  })  : _client = client ?? http.Client(),
        _authSession = authSession ?? const AuthSession();

  final http.Client _client;
  final AuthSession _authSession;
  final Duration timeout;

  Uri _buildUri(String path) {
    final String normalizedPath = path.startsWith('/') ? path : '/$path';

    return Uri.parse('${AppConfig.apiBaseUrl}$normalizedPath');
  }

  Map<String, String> _buildHeaders({
    Map<String, String>? headers,
    bool includeContentType = false,
  }) {
    return <String, String>{
      'Accept': 'application/json',
      if (includeContentType) 'Content-Type': 'application/json',
      ..._authSession.authorizationHeaders,
      ...?headers,
    };
  }

  Future<Map<String, dynamic>> get(
    String path, {
    Map<String, String>? headers,
  }) async {
    final http.Response response = await _client
        .get(
          _buildUri(path),
          headers: _buildHeaders(headers: headers),
        )
        .timeout(timeout);

    return _handleResponse(response);
  }

  Future<Map<String, dynamic>> post(
    String path, {
    Map<String, String>? headers,
    Object? body,
  }) async {
    final http.Response response = await _client
        .post(
          _buildUri(path),
          headers: _buildHeaders(
            headers: headers,
            includeContentType: true,
          ),
          body: body == null ? null : jsonEncode(body),
        )
        .timeout(timeout);

    return _handleResponse(response);
  }

  Map<String, dynamic> _handleResponse(http.Response response) {
    final Object? decodedBody =
        response.body.isEmpty ? null : jsonDecode(response.body);

    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (decodedBody is Map<String, dynamic>) {
        return decodedBody;
      }

      return <String, dynamic>{
        'data': decodedBody,
      };
    }

    throw ApiException(
      statusCode: response.statusCode,
      message: _extractErrorMessage(decodedBody),
    );
  }

  String _extractErrorMessage(Object? body) {
    if (body is Map<String, dynamic>) {
      final Object? message = body['message'] ?? body['detail'];

      if (message is String && message.isNotEmpty) {
        return message;
      }
    }

    return 'Request failed.';
  }

  void close() {
    _client.close();
  }
}