import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'main.dart' show baseUrl;

class AuthService {
  static Future<String?> login(String username, String password) async {
    final res = await http.post(Uri.parse("$baseUrl/login"),
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({"username": username, "password": password}));
    if (res.statusCode == 200) {
      final token = jsonDecode(res.body)["token"];
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString("token", token);
      await prefs.setString("username", username);
      return null; // no error
    }
    return jsonDecode(res.body)["detail"] ?? "Login failed";
  }

  static Future<String?> register(String username, String password) async {
    final res = await http.post(Uri.parse("$baseUrl/register"),
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({"username": username, "password": password}));
    if (res.statusCode == 200) return null;
    return jsonDecode(res.body)["detail"] ?? "Registration failed";
  }

  static Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString("token");
  }

  static Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove("token");
  }
}
