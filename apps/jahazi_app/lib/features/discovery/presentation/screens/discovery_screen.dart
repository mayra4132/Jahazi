import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:jahazi_app/app/theme/app_spacing.dart';
import 'package:jahazi_app/core/config/app_config.dart';

class DiscoveryScreen extends StatelessWidget {
  const DiscoveryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('JAHAZI')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.lg),
          children: <Widget>[
            Text(
              'Explore Zanzibar with confidence.',
              style: Theme.of(context).textTheme.headlineLarge,
            ),
            const SizedBox(height: AppSpacing.md),
            Text(
              'The application foundation is ready for real attraction data, '
              'authentication, maps, itineraries, and the travel assistant.',
              style: Theme.of(context).textTheme.bodyLarge,
            ),
            const SizedBox(height: AppSpacing.lg),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Text(
                      'Environment',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    const SizedBox(height: AppSpacing.sm),
                    Text('API: ${AppConfig.apiBaseUrl}'),
                  ],
                ),
              ),
            ),
            const SizedBox(height: AppSpacing.lg),
            FilledButton(
              onPressed: () => context.goNamed('register'),
              child: const Text('Create account'),
            ),
            const SizedBox(height: AppSpacing.sm),
            OutlinedButton(
              onPressed: () => context.goNamed('sign-in'),
              child: const Text('Sign in'),
            ),
          ],
        ),
      ),
    );
  }
}

