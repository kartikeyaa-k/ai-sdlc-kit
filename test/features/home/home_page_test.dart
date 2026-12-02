import 'package:ai_sdlc_kit/features/home/presentation/home_page.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> pumpHome(WidgetTester tester) {
  return tester.pumpWidget(
    const MaterialApp(home: HomePage(balanceInFils: 1234550)),
  );
}

void main() {
  test('formats fils as AED with two decimals', () {
    expect(formatAed(1234550), 'AED 12345.50');
    expect(formatAed(5), 'AED 0.05');
  });

  testWidgets('balance is visible by default', (tester) async {
    await pumpHome(tester);

    expect(find.text('AED 12345.50'), findsOneWidget);
    expect(find.byTooltip('Hide balance'), findsOneWidget);
  });

  testWidgets('tapping the eye hides the balance', (tester) async {
    await pumpHome(tester);

    await tester.tap(find.byTooltip('Hide balance'));
    await tester.pump();

    expect(find.text(hiddenBalance), findsOneWidget);
    expect(find.textContaining('12345'), findsNothing);
    expect(find.byTooltip('Show balance'), findsOneWidget);
  });

  testWidgets('tapping again shows the balance', (tester) async {
    await pumpHome(tester);

    await tester.tap(find.byTooltip('Hide balance'));
    await tester.pump();
    await tester.tap(find.byTooltip('Show balance'));
    await tester.pump();

    expect(find.text('AED 12345.50'), findsOneWidget);
  });
}
