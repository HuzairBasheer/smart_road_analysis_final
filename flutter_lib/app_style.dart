import 'package:flutter/material.dart';

/// Shared design tokens matching video_check_screen.dart's existing look -
/// reused here so every screen matches instead of introducing a new style.
const Color kAccent = Color(0xFF2F6FED);
const Color kBg = Color(0xFFF5F6FA);

Widget kPanel({required Widget child}) => Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 20),
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.04), blurRadius: 16, offset: const Offset(0, 4))],
      ),
      child: child,
    );

Widget kSectionLabel(String text) => Padding(
      padding: const EdgeInsets.only(bottom: 10, top: 4),
      child: Text(text.toUpperCase(),
          style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, letterSpacing: 1.1, color: Colors.grey.shade600)),
    );

Widget kStatTile(IconData icon, String label, String value, Color accent) {
  return Container(
    padding: const EdgeInsets.all(14),
    margin: const EdgeInsets.only(bottom: 8),
    decoration: BoxDecoration(color: accent.withOpacity(0.07), borderRadius: BorderRadius.circular(14)),
    child: Row(children: [
      Icon(icon, size: 20, color: accent),
      const SizedBox(width: 10),
      Expanded(child: Text(label, style: TextStyle(fontSize: 13, color: Colors.grey.shade700))),
      Text(value, style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: accent)),
    ]),
  );
}

ThemeData kAppTheme() {
  return ThemeData(
    useMaterial3: true,
    scaffoldBackgroundColor: kBg,
    colorScheme: ColorScheme.fromSeed(seedColor: kAccent),
    appBarTheme: const AppBarTheme(backgroundColor: kBg, foregroundColor: Colors.black87, elevation: 0, centerTitle: false),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: kAccent,
        foregroundColor: Colors.white,
        padding: const EdgeInsets.symmetric(vertical: 14),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        elevation: 0,
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: kAccent,
        side: const BorderSide(color: kAccent),
        padding: const EdgeInsets.symmetric(vertical: 14),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: Colors.white,
      indicatorColor: kAccent.withOpacity(0.12),
    ),
  );
}
