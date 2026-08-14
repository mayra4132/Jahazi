import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:jahazi_app/app/theme/app_spacing.dart';

class RegisterScreen extends StatelessWidget {
  const RegisterScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Create account')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.lg),
          children: <Widget>[
            Text(
              'Start planning your Zanzibar visit.',
              style: Theme.of(context).textTheme.headlineSmall,
            ),
            const SizedBox(height: AppSpacing.lg),
            const TextField(
              keyboardType: TextInputType.emailAddress,
              autofillHints: <String>[AutofillHints.email],
              decoration: InputDecoration(labelText: 'Email'),
            ),
            const SizedBox(height: AppSpacing.md),
            const TextField(
              obscureText: true,
              autofillHints: <String>[AutofillHints.newPassword],
              decoration: InputDecoration(labelText: 'Password'),
            ),
            const SizedBox(height: AppSpacing.lg),
            FilledButton(
              onPressed: null,
              child: const Text('Connect registration API'),
            ),
            const SizedBox(height: AppSpacing.md),
            TextButton(
              onPressed: () => context.goNamed('sign-in'),
              child: const Text('Already have an account? Sign in'),
            ),
          ],
        ),
      ),
    );
  }
}

