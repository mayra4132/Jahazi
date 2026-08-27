import 'package:flutter_test/flutter_test.dart';
import 'package:jahazi_app/app/app.dart';

void main() {
  testWidgets('shows splash then navigates to sign in', (tester) async {
    await tester.pumpWidget(const JahaziApp());

    expect(find.text('JAHAZI'), findsOneWidget);

    await tester.pump(const Duration(seconds: 2));
    await tester.pumpAndSettle();

    expect(find.text('Sign in'), findsOneWidget);
    expect(find.text('Welcome back.'), findsOneWidget);
    expect(find.text('Email'), findsOneWidget);
    expect(find.text('Password'), findsOneWidget);
  });
}
