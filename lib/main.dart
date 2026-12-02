import 'package:material_ui/material_ui.dart';

import 'features/home/presentation/home_page.dart';

void main() {
  runApp(const DemoBankApp());
}

class DemoBankApp extends StatelessWidget {
  const DemoBankApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Demo Bank',
      theme: ThemeData(colorSchemeSeed: Colors.deepPurple),
      home: const HomePage(balanceInFils: 1234550),
    );
  }
}
