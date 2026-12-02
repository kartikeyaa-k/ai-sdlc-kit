import 'package:material_ui/material_ui.dart';

/// Home screen showing the account balance, with a hide/show toggle.
///
/// Money is held as an integer number of fils (1 AED = 100 fils),
/// never as a double. When hidden, the amount is not rendered at all.
class HomePage extends StatefulWidget {
  const HomePage({super.key, required this.balanceInFils});

  final int balanceInFils;

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  bool _hidden = false;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Home')),
      body: Center(
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              _hidden ? hiddenBalance : formatAed(widget.balanceInFils),
              style: Theme.of(context).textTheme.headlineMedium,
            ),
            IconButton(
              tooltip: _hidden ? 'Show balance' : 'Hide balance',
              icon: Icon(_hidden ? Icons.visibility : Icons.visibility_off),
              onPressed: () => setState(() => _hidden = !_hidden),
            ),
          ],
        ),
      ),
    );
  }
}

/// Shown instead of the amount while the balance is hidden.
const hiddenBalance = 'AED ••••';

/// Formats fils as `AED 12345.50`.
String formatAed(int fils) {
  final dirhams = fils ~/ 100;
  final rest = (fils % 100).toString().padLeft(2, '0');
  return 'AED $dirhams.$rest';
}
