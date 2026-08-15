import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:jahazi_app/core/config/app_config.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

class ApiService {
  ApiService({http.Client? client}) : _client = client ?? http.Client();

  final http.Client _client;

  Uri _uri(String path, [Map<String, String>? query]) {
    final base = AppConfig.apiBaseUrl.replaceAll(RegExp(r'/+$'), '');
    return Uri.parse('$base$path').replace(queryParameters: query);
  }

  Future<Map<String, dynamic>> healthDatabase() async {
    final response = await _client.get(_uri('/health/database'));
    return _decodeObject(response);
  }

  Future<Map<String, dynamic>> register({
    required String email,
    required String password,
    String? fullName,
  }) async {
    final response = await _client.post(
      _uri('/api/v1/auth/register'),
      headers: const {'Content-Type': 'application/json'},
      body: jsonEncode({
        'email': email.trim(),
        'password': password,
        'full_name': fullName?.trim().isEmpty == true ? null : fullName?.trim(),
      }),
    );
    return _decodeObject(response);
  }

  Future<Map<String, dynamic>> signIn({
    required String email,
    required String password,
  }) async {
    final response = await _client.post(
      _uri('/api/v1/auth/sign-in'),
      headers: const {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email.trim(), 'password': password}),
    );
    return _decodeObject(response);
  }

  Future<Map<String, dynamic>> attractions({
    int page = 1,
    int pageSize = 10,
    String? search,
    String? category,
    String? area,
    String? priceBand,
    double? minLatitude,
    double? maxLatitude,
    double? minLongitude,
    double? maxLongitude,
    bool? hasCoordinates,
  }) async {
    final query = <String, String>{
      'page': '$page',
      'page_size': '$pageSize',
    };

    void addText(String key, String? value) {
      final trimmed = value?.trim();
      if (trimmed != null && trimmed.isNotEmpty) query[key] = trimmed;
    }

    addText('search', search);
    addText('category', category);
    addText('area', area);
    addText('price_band', priceBand);

    if (minLatitude != null) query['min_latitude'] = '$minLatitude';
    if (maxLatitude != null) query['max_latitude'] = '$maxLatitude';
    if (minLongitude != null) query['min_longitude'] = '$minLongitude';
    if (maxLongitude != null) query['max_longitude'] = '$maxLongitude';
    if (hasCoordinates != null) query['has_coordinates'] = '$hasCoordinates';

    final response = await _client.get(_uri('/api/v1/attractions', query));
    return _decodeObject(response);
  }

  Future<Map<String, dynamic>> attractionDetail(String idOrSlug) async {
    final identifier = Uri.encodeComponent(idOrSlug.trim());
    final response = await _client.get(_uri('/api/v1/attractions/$identifier'));
    return _decodeObject(response);
  }

  Map<String, dynamic> _decodeObject(http.Response response) {
    dynamic decoded;
    try {
      decoded = response.body.isEmpty ? <String, dynamic>{} : jsonDecode(response.body);
    } catch (_) {
      throw ApiException('Server returned an invalid response.', statusCode: response.statusCode);
    }

    if (response.statusCode < 200 || response.statusCode >= 300) {
      String message = 'Request failed (${response.statusCode}).';
      if (decoded is Map<String, dynamic>) {
        final error = decoded['error'];
        if (error is Map && error['message'] is String) {
          message = error['message'] as String;
        } else if (decoded['detail'] is String) {
          message = decoded['detail'] as String;
        }
      }
      throw ApiException(message, statusCode: response.statusCode);
    }

    if (decoded is! Map<String, dynamic>) {
      throw ApiException('Server returned an unexpected response format.');
    }
    return decoded;
  }
}
