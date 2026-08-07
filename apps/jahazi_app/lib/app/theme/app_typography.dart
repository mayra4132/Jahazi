import 'package:flutter/material.dart';
import 'package:jahazi_app/app/theme/app_colors.dart';

abstract final class AppTypography {
  static const TextTheme textTheme = TextTheme(
    headlineLarge: TextStyle(
      color: AppColors.ink,
      fontSize: 32,
      fontWeight: FontWeight.w700,
      height: 1.2,
    ),
    headlineSmall: TextStyle(
      color: AppColors.ink,
      fontSize: 24,
      fontWeight: FontWeight.w700,
      height: 1.25,
    ),
    titleLarge: TextStyle(
      color: AppColors.ink,
      fontSize: 20,
      fontWeight: FontWeight.w600,
      height: 1.3,
    ),
    bodyLarge: TextStyle(
      color: AppColors.ink,
      fontSize: 16,
      height: 1.5,
    ),
    bodyMedium: TextStyle(
      color: AppColors.ink,
      fontSize: 14,
      height: 1.45,
    ),
  );
}

