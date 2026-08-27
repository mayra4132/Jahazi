import 'package:flutter/material.dart';
import 'package:jahazi_app/app/theme/app_colors.dart';

abstract final class AppTypography {
  static const TextTheme textTheme = TextTheme(
    // Heading 1
    headlineLarge: TextStyle(
      color: AppColors.text,
      fontSize: 32,
      fontWeight: FontWeight.w700,
      height: 1.2,
    ),

    // Heading 2
    headlineSmall: TextStyle(
      color: AppColors.text,
      fontSize: 24,
      fontWeight: FontWeight.w600,
      height: 1.25,
    ),

    // Body
    bodyLarge: TextStyle(
      color: AppColors.text,
      fontSize: 16,
      fontWeight: FontWeight.w400,
      height: 1.5,
    ),

    // Caption
    bodySmall: TextStyle(
      color: AppColors.text,
      fontSize: 12,
      fontWeight: FontWeight.w400,
      height: 1.4,
    ),

    // Button
    labelLarge: TextStyle(
      color: AppColors.text,
      fontSize: 16,
      fontWeight: FontWeight.w600,
    ),
  );
}
