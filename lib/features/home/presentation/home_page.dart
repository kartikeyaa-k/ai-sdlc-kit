import 'package:material_ui/material_ui.dart';

/// Home screen showing the account balance.
///
/// Money is held as an integer number of fils (1 AED = 100 fils),
/// never as a double.
class HomePage extends StatelessWidget {
  const HomePage({super.key, required this.balanceInFils});

  final int balanceInFils;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Home')),
      body: Center(
        child: Text(
          formatAed(balanceInFils),
          style: Theme.of(context).textTheme.headlineMedium,
        ),
      ),
    );
  }
}

/// Formats fils as `AED 12345.50`.
String formatAed(int fils) {
  final dirhams = fils ~/ 100;
  final rest = (fils % 100).toString().padLeft(2, '0');
  return 'AED $dirhams.$rest';
}
