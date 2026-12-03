import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';
import 'main.dart' show baseUrl;
import 'auth_service.dart';

class VideoCheckScreen extends StatefulWidget {
  const VideoCheckScreen({super.key});
  @override
  State<VideoCheckScreen> createState() => _VideoCheckScreenState();
}

class _VideoCheckScreenState extends State<VideoCheckScreen> {
  Map<String, dynamic>? result;
  bool loading = false;
  String? errorMsg;

  String direction = "left_to_right";
  bool enableHelmet = false;
  bool enablePlate = true;
  bool enableAmbulance = true;
  bool enableWrongway = true;
  bool enableTriple = true;

  static const _directionOptions = [
    {"value": "left_to_right", "label": "Left → Right", "icon": Icons.east},
    {"value": "right_to_left", "label": "Right → Left", "icon": Icons.west},
    {"value": "top_to_bottom", "label": "Top → Bottom", "icon": Icons.south},
    {"value": "bottom_to_top", "label": "Bottom → Top", "icon": Icons.north},
  ];

  Future<void> pickAndAnalyze(ImageSource source) async {
    final picked = await ImagePicker().pickVideo(source: source);
    if (picked == null) return;
    setState(() {
      loading = true;
      result = null;
      errorMsg = null;
    });

    try {
      final token = await AuthService.getToken();
      var request = http.MultipartRequest("POST", Uri.parse("$baseUrl/analyze-video"));
      request.headers["Authorization"] = "Bearer $token";
      request.fields["direction"] = direction;
      request.fields["enable_helmet"] = enableHelmet.toString();
      request.fields["enable_plate"] = enablePlate.toString();
      request.fields["enable_ambulance"] = enableAmbulance.toString();
      request.fields["enable_wrongway"] = enableWrongway.toString();
      request.fields["enable_triple"] = enableTriple.toString();
      request.files.add(await http.MultipartFile.fromPath("file", picked.path));
      final streamed = await request.send().timeout(const Duration(minutes: 10));
      final res = await http.Response.fromStream(streamed);
      if (res.statusCode == 200) {
        setState(() {
          result = jsonDecode(res.body);
          loading = false;
        });
      } else {
        setState(() {
          errorMsg = "Server error ${res.statusCode}: ${res.body}";
          loading = false;
        });
      }
    } catch (e) {
      setState(() {
        errorMsg = "Upload failed: $e";
        loading = false;
      });
    }
  }

  // ---------- UI building blocks ----------

  Widget _sectionLabel(String text) => Padding(
        padding: const EdgeInsets.only(bottom: 10, top: 4),
        child: Text(
          text.toUpperCase(),
          style: TextStyle(
            fontSize: 12,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.1,
            color: Colors.grey.shade600,
          ),
        ),
      );

  Widget _panel({required Widget child}) => Container(
        width: double.infinity,
        margin: const EdgeInsets.only(bottom: 20),
        padding: const EdgeInsets.all(18),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(18),
          boxShadow: [
            BoxShadow(color: Colors.black.withOpacity(0.04), blurRadius: 16, offset: const Offset(0, 4)),
          ],
        ),
        child: child,
      );

  Widget _directionPicker() {
    return Wrap(
      spacing: 10,
      runSpacing: 10,
      children: _directionOptions.map((opt) {
        final selected = direction == opt["value"];
        return GestureDetector(
          onTap: () => setState(() => direction = opt["value"] as String),
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 150),
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(
              color: selected ? const Color(0xFF2F6FED) : Colors.grey.shade100,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(opt["icon"] as IconData, size: 16, color: selected ? Colors.white : Colors.grey.shade700),
                const SizedBox(width: 6),
                Text(
                  opt["label"] as String,
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: selected ? Colors.white : Colors.grey.shade800,
                  ),
                ),
              ],
            ),
          ),
        );
      }).toList(),
    );
  }

  Widget _toggleTile({
    required IconData icon,
    required String label,
    required String sublabel,
    required bool value,
    required ValueChanged<bool> onChanged,
  }) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        children: [
          Container(
            width: 38,
            height: 38,
            decoration: BoxDecoration(
              color: value ? const Color(0xFF2F6FED).withOpacity(0.1) : Colors.grey.shade100,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(icon, size: 19, color: value ? const Color(0xFF2F6FED) : Colors.grey.shade500),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w600)),
                Text(sublabel, style: TextStyle(fontSize: 12, color: Colors.grey.shade500)),
              ],
            ),
          ),
          Switch(value: value, onChanged: onChanged, activeColor: const Color(0xFF2F6FED)),
        ],
      ),
    );
  }

  Widget _statTile(IconData icon, String label, String value, Color accent) {
    return Container(
      padding: const EdgeInsets.all(14),
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: accent.withOpacity(0.07),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Row(
        children: [
          Icon(icon, size: 20, color: accent),
          const SizedBox(width: 10),
          Expanded(child: Text(label, style: TextStyle(fontSize: 13, color: Colors.grey.shade700))),
          Text(value, style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: accent)),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F6FA),
      appBar: AppBar(
        title: const Text("Video Analysis", style: TextStyle(fontWeight: FontWeight.w700)),
        backgroundColor: const Color(0xFFF5F6FA),
        foregroundColor: Colors.black87,
        elevation: 0,
        centerTitle: false,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _panel(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _sectionLabel("Correct direction of travel"),
                  _directionPicker(),
                  const SizedBox(height: 18),
                  Divider(color: Colors.grey.shade200, height: 1),
                  const SizedBox(height: 14),
                  _sectionLabel("Detection models"),
                  _toggleTile(
                    icon: Icons.sports_motorsports,
                    label: "Helmet detection",
                    sublabel: "Custom-trained model",
                    value: enableHelmet,
                    onChanged: (v) => setState(() => enableHelmet = v),
                  ),
                  _toggleTile(
                    icon: Icons.pin,
                    label: "License plate detection",
                    sublabel: "Custom-trained model + EasyOCR",
                    value: enablePlate,
                    onChanged: (v) => setState(() => enablePlate = v),
                  ),
                  _toggleTile(
                    icon: Icons.local_hospital,
                    label: "Ambulance detection",
                    sublabel: "Flags emergency vehicles",
                    value: enableAmbulance,
                    onChanged: (v) => setState(() => enableAmbulance = v),
                  ),
                  _toggleTile(
                    icon: Icons.signpost,
                    label: "Wrong-way detection",
                    sublabel: "Uses direction set above",
                    value: enableWrongway,
                    onChanged: (v) => setState(() => enableWrongway = v),
                  ),
                  _toggleTile(
                    icon: Icons.groups,
                    label: "Triple-riding detection",
                    sublabel: "Flags overloaded motorcycles",
                    value: enableTriple,
                    onChanged: (v) => setState(() => enableTriple = v),
                  ),
                ],
              ),
            ),
            Row(
              children: [
                Expanded(
                  child: ElevatedButton.icon(
                    onPressed: loading ? null : () => pickAndAnalyze(ImageSource.camera),
                    icon: const Icon(Icons.videocam, size: 20),
                    label: const Text("Record"),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF2F6FED),
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                      elevation: 0,
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: loading ? null : () => pickAndAnalyze(ImageSource.gallery),
                    icon: const Icon(Icons.video_library, size: 20),
                    label: const Text("Gallery"),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: const Color(0xFF2F6FED),
                      side: const BorderSide(color: Color(0xFF2F6FED)),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 20),
            if (loading)
              _panel(
                child: Column(
                  children: [
                    const CircularProgressIndicator(color: Color(0xFF2F6FED)),
                    const SizedBox(height: 12),
                    Text(
                      "Analyzing footage — this can take a couple minutes\nfor longer videos",
                      textAlign: TextAlign.center,
                      style: TextStyle(color: Colors.grey.shade600, fontSize: 13),
                    ),
                  ],
                ),
              ),
            if (errorMsg != null)
              _panel(
                child: Row(
                  children: [
                    const Icon(Icons.error_outline, color: Colors.redAccent),
                    const SizedBox(width: 10),
                    Expanded(child: Text(errorMsg!, style: const TextStyle(color: Colors.redAccent))),
                  ],
                ),
              ),
            if (result != null)
              _panel(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _sectionLabel("Results"),
                    _statTile(Icons.directions_car, "Peak vehicles", "${result!['max_vehicles']}", const Color(0xFF2F6FED)),
                    _statTile(Icons.groups, "Triple-riding events",
                        "${(result!['triple_riding_events'] as List).length}", Colors.deepOrange),
                    _statTile(Icons.pin, "Plates read", "${(result!['plates'] as List).length}", Colors.purple),
                    _statTile(Icons.local_hospital, "Ambulance detections",
                        "${(result!['ambulance_events'] as List).length}", Colors.teal),
                    _statTile(Icons.signpost, "Wrong-way events",
                        "${(result!['wrong_way_events'] as List).length}", Colors.redAccent),
                    if ((result!['plates'] as List).isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Text("Plate reads",
                          style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: Colors.grey.shade600)),
                      const SizedBox(height: 6),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: (result!['plates'] as List)
                            .map((p) => Chip(
                                  label: Text("$p", style: const TextStyle(fontSize: 12.5)),
                                  backgroundColor: Colors.grey.shade100,
                                  visualDensity: VisualDensity.compact,
                                ))
                            .toList(),
                      ),
                    ],
                    const SizedBox(height: 18),
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton.icon(
                        onPressed: () => launchUrl(
                          Uri.parse("$baseUrl/download-annotated-video/${result!['upload_id']}"),
                          mode: LaunchMode.externalApplication,
                        ),
                        icon: const Icon(Icons.download),
                        label: const Text("Download Annotated Video"),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: Colors.black87,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(vertical: 14),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                          elevation: 0,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
