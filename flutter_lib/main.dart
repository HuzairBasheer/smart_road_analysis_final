import 'package:flutter/material.dart';
import 'login_screen.dart';

// IMPORTANT: update to match your laptop's hotspot IP (run `ipconfig` on laptop,
// find the adapter your phone connects to - usually 192.168.137.1 with Windows
// Mobile Hotspot).
const String backendIP = "http://10.0.2.2:8000";
const String baseUrl = "$backendIP";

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
