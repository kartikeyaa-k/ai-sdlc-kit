import 'package:ai_sdlc_kit/features/home/presentation/home_page.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('formats fils as AED with two decimals', () {
    expect(formatAed(1234550), 'AED 12345.50');
    expect(formatAed(5), 'AED 0.05');
  });

  testWidgets('shows the balance', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(home: HomePage(balanceInFils: 1234550)),
    );

    expect(find.text('AED 12345.50'), findsOneWidget);
  });
}
