import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:jahazi_app/app/theme/app_spacing.dart';
import 'package:jahazi_app/core/network/api_service.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _fullName = TextEditingController();
  final _api = ApiService();
  bool _loading = false;
  String? _message;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    _fullName.dispose();
    super.dispose();
  }

  Future<void> _register() async {
    setState(() { _loading = true; _message = null; });
    try {
      final result = await _api.register(
        email: _email.text,
        password: _password.text,
        fullName: _fullName.text,
      );
      final user = result['user'] as Map<String, dynamic>?;
      if (!mounted) return;
      setState(() => _message = 'Registered successfully: ${user?['email'] ?? _email.text}');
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
      appBar: AppBar(title: const Text('Create account')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.lg),
          children: <Widget>[
            Text('Start planning your Zanzibar visit.', style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: AppSpacing.lg),
            TextField(controller: _fullName, decoration: const InputDecoration(labelText: 'Full name')),
            const SizedBox(height: AppSpacing.md),
            TextField(controller: _email, keyboardType: TextInputType.emailAddress, autofillHints: const [AutofillHints.email], decoration: const InputDecoration(labelText: 'Email')),
            const SizedBox(height: AppSpacing.md),
            TextField(controller: _password, obscureText: true, autofillHints: const [AutofillHints.newPassword], decoration: const InputDecoration(labelText: 'Password (8+ chars, upper/lower/number)')),
            const SizedBox(height: AppSpacing.lg),
            FilledButton(onPressed: _loading ? null : _register, child: Text(_loading ? 'Creating...' : 'Create account')),
            if (_message != null) ...[
              const SizedBox(height: AppSpacing.md),
              Text(_message!),
            ],
            const SizedBox(height: AppSpacing.md),
            TextButton(onPressed: () => context.goNamed('sign-in'), child: const Text('Already have an account? Sign in')),
          ],
        ),
      ),
    );
  }
}
