import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';
import 'main.dart' show baseUrl;
import 'auth_service.dart';

class RoadCheckScreen extends StatefulWidget {
  const RoadCheckScreen({super.key});
  @override
  State<RoadCheckScreen> createState() => _RoadCheckScreenState();
}

class _RoadCheckScreenState extends State<RoadCheckScreen> {
  File? image;
  Map<String, dynamic>? result;
  bool loading = false;

  Future<void> pickAndAnalyze(ImageSource source) async {
    final picked = await ImagePicker().pickImage(source: source);
    if (picked == null) return;
    setState(() { image = File(picked.path); loading = true; result = null; });

    var request = http.MultipartRequest("POST", Uri.parse("$baseUrl/analyze-road-image"));
    final token = await AuthService.getToken();
    request.headers["Authorization"] = "Bearer $token";
    request.files.add(await http.MultipartFile.fromPath("file", picked.path));
    final streamed = await request.send();
    final res = await http.Response.fromStream(streamed);
    setState(() { result = jsonDecode(res.body); loading = false; });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Road Safety Check")),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: [
                ElevatedButton.icon(onPressed: () => pickAndAnalyze(ImageSource.camera), icon: const Icon(Icons.camera_alt), label: const Text("Camera")),
                ElevatedButton.icon(onPressed: () => pickAndAnalyze(ImageSource.gallery), icon: const Icon(Icons.photo), label: const Text("Gallery")),
              ],
            ),
            const SizedBox(height: 16),
            if (image != null) Image.file(image!, height: 250),
            const SizedBox(height: 16),
            if (loading) const CircularProgressIndicator(),
            if (result != null) Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text("Risk Level: ${result!['risk_level']} (${result!['risk_score']}/100)", style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                  const SizedBox(height: 8),
                  const Text("Factors:", style: TextStyle(fontWeight: FontWeight.bold)),
                  ...List<String>.from(result!['contributing_factors']).map((f) => Text("• $f")),
                  const SizedBox(height: 8),
                  const Text("Suggestions:", style: TextStyle(fontWeight: FontWeight.bold)),
                  ...List<String>.from(result!['suggestions']).map((s) => Text("• $s")),
                ]),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
