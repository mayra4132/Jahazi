import 'package:flutter/material.dart';
import 'package:jahazi_app/app/router.dart';
import 'package:jahazi_app/app/theme/app_theme.dart';

class JahaziApp extends StatelessWidget {
  const JahaziApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      title: 'JAHAZI',
      debugShowCheckedModeBanner: false,
      routerConfig: appRouter,
      theme: AppTheme.light,
    );
  }
}

