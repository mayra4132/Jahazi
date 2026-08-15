import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:jahazi_app/app/theme/app_spacing.dart';
import 'package:jahazi_app/core/network/api_service.dart';

class SignInScreen extends StatefulWidget {
  const SignInScreen({super.key});

  @override
  State<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends State<SignInScreen> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _api = ApiService();
  bool _loading = false;
  String? _message;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _signIn() async {
    setState(() { _loading = true; _message = null; });
    try {
      final result = await _api.signIn(email: _email.text, password: _password.text);
      final user = result['user'] as Map<String, dynamic>?;
      if (!mounted) return;
      setState(() => _message = 'Signed in successfully: ${user?['email'] ?? _email.text}');
    } on ApiException catch (e) {
      if (mounted) setState(() => _message = e.message);
    } catch (e) {
      if (mounted) setState(() => _message = 'Cannot reach the backend: $e');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Sign in')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.lg),
          children: <Widget>[
            Text('Welcome back.', style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: AppSpacing.lg),
            TextField(controller: _email, keyboardType: TextInputType.emailAddress, autofillHints: const [AutofillHints.email], decoration: const InputDecoration(labelText: 'Email')),
            const SizedBox(height: AppSpacing.md),
            TextField(controller: _password, obscureText: true, autofillHints: const [AutofillHints.password], decoration: const InputDecoration(labelText: 'Password')),
            const SizedBox(height: AppSpacing.lg),
            FilledButton(onPressed: _loading ? null : _signIn, child: Text(_loading ? 'Signing in...' : 'Sign in')),
            if (_message != null) ...[
              const SizedBox(height: AppSpacing.md),
              Text(_message!),
            ],
            const SizedBox(height: AppSpacing.md),
            TextButton(onPressed: () => context.goNamed('register'), child: const Text('Create an account')),
          ],
        ),
      ),
    );
  }
}
