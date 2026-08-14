import 'package:flutter_test/flutter_test.dart';
import 'package:jahazi_app/app/app.dart';

void main() {
  testWidgets('shows the JAHAZI discovery foundation', (tester) async {
    await tester.pumpWidget(const JahaziApp());

    expect(find.text('JAHAZI'), findsOneWidget);
    expect(find.text('Explore Zanzibar with confidence.'), findsOneWidget);
    expect(find.text('Create account'), findsOneWidget);
  });
}
