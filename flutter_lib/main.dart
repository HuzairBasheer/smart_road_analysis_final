import 'package:flutter/material.dart';
import 'login_screen.dart';

// Override for a physical phone with:
// flutter build apk --dart-define=BACKEND_URL=http://192.168.137.1:8000
// The default keeps Android emulator development working.
const String baseUrl = String.fromEnvironment(
  'BACKEND_URL',
  defaultValue: 'http://10.0.2.2:8000',
);

void main() => runApp(const MyApp());

class MyApp extends StatelessWidget {
  const MyApp({super.key});
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Smart Traffic System',
      theme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: Colors.teal,
      ),
      home: const LoginScreen(),
    );
  }
}
