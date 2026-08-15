import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:jahazi_app/app/theme/app_spacing.dart';
import 'package:jahazi_app/core/config/app_config.dart';
import 'package:jahazi_app/core/network/api_service.dart';

class DiscoveryScreen extends StatefulWidget {
  const DiscoveryScreen({super.key});

  @override
  State<DiscoveryScreen> createState() => _DiscoveryScreenState();
}

class _DiscoveryScreenState extends State<DiscoveryScreen> {
  final _api = ApiService();
  bool _checking = false;
  String _status = 'Not checked yet';
  int? _attractionCount;

  Future<void> _checkConnection() async {
    setState(() { _checking = true; _status = 'Checking...'; });
    try {
      final health = await _api.healthDatabase();
      final attractions = await _api.attractions();
      final pagination = attractions['pagination'] as Map<String, dynamic>?;
      if (!mounted) return;
      setState(() {
        _status = '${health['status']} - database ${health['database']}';
        _attractionCount = pagination?['total_items'] as int?;
      });
    } catch (e) {
      if (mounted) setState(() => _status = 'Connection failed: $e');
    } finally {
      if (mounted) setState(() => _checking = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('JAHAZI')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.lg),
          children: <Widget>[
            Text('Explore Zanzibar with confidence.', style: Theme.of(context).textTheme.headlineLarge),
            const SizedBox(height: AppSpacing.md),
            Text('This screen can verify Flutter → FastAPI → PostgreSQL.', style: Theme.of(context).textTheme.bodyLarge),
            const SizedBox(height: AppSpacing.lg),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: <Widget>[
                  Text('Connection', style: Theme.of(context).textTheme.titleLarge),
                  const SizedBox(height: AppSpacing.sm),
                  Text('API: ${AppConfig.apiBaseUrl}'),
                  Text('Status: $_status'),
                  if (_attractionCount != null) Text('Attractions in database: $_attractionCount'),
                  const SizedBox(height: AppSpacing.md),
                  FilledButton(onPressed: _checking ? null : _checkConnection, child: Text(_checking ? 'Checking...' : 'Test full connection')),
                ]),
              ),
            ),
            const SizedBox(height: AppSpacing.lg),
            FilledButton(onPressed: () => context.goNamed('register'), child: const Text('Create account')),
            const SizedBox(height: AppSpacing.sm),
            OutlinedButton(onPressed: () => context.goNamed('sign-in'), child: const Text('Sign in')),
          ],
        ),
      ),
    );
  }
}
