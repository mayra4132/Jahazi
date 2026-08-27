import 'package:flutter/material.dart';
import 'package:jahazi_app/core/widgets/app_state_view.dart';

class AppErrorView extends StatelessWidget {
  const AppErrorView({
    this.message = 'Something went wrong.',
    this.onRetry,
    super.key,
  });

  final String message;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    return AppStateView(
      title: 'Something went wrong',
      message: message,
      icon: Icons.error_outline,
      actionLabel: onRetry != null ? 'Retry' : null,
      onAction: onRetry,
    );
  }
}
