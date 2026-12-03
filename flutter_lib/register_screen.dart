import 'package:flutter/material.dart';
import 'auth_service.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});
  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final userCtrl = TextEditingController();
  final passCtrl = TextEditingController();
  String? error;
  String? success;
  bool loading = false;

  Future<void> doRegister() async {
    setState(() { loading = true; error = null; success = null; });
    final err = await AuthService.register(userCtrl.text.trim(), passCtrl.text);
    setState(() {
      loading = false;
      if (err == null) {
        success = "Registered! Go back and log in.";
      } else {
        error = err;
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Register")),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            TextField(controller: userCtrl, decoration: const InputDecoration(labelText: "Choose a username", border: OutlineInputBorder())),
            const SizedBox(height: 12),
            TextField(controller: passCtrl, obscureText: true, decoration: const InputDecoration(labelText: "Choose a password", border: OutlineInputBorder())),
            const SizedBox(height: 16),
            if (error != null) Text(error!, style: const TextStyle(color: Colors.red)),
            if (success != null) Text(success!, style: const TextStyle(color: Colors.green)),
            const SizedBox(height: 8),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: loading ? null : doRegister,
                child: loading ? const CircularProgressIndicator() : const Text("Register"),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
