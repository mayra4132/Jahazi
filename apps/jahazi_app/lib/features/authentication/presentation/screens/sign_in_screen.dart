import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:jahazi_app/app/theme/app_spacing.dart';

class SignInScreen extends StatelessWidget {
  const SignInScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Sign in')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.lg),
          children: <Widget>[
            Text(
              'Welcome back.',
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
              autofillHints: <String>[AutofillHints.password],
              decoration: InputDecoration(labelText: 'Password'),
            ),
            const SizedBox(height: AppSpacing.lg),
            FilledButton(
              onPressed: null,
              child: const Text('Connect sign-in API'),
            ),
            const SizedBox(height: AppSpacing.md),
            TextButton(
              onPressed: () => context.goNamed('register'),
              child: const Text('Create an account'),
            ),
          ],
        ),
      ),
    );
  }
}

