import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';
import 'main.dart' show baseUrl;
import 'auth_service.dart';
import 'app_style.dart';
import 'dart:ui';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});
  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  List<dynamic> uploads = [];
  bool loading = true;
  String? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    setState(() { loading = true; error = null; });
    final token = await AuthService.getToken();
    try {
      final res = await http.get(Uri.parse("$baseUrl/history"), headers: {"Authorization": "Bearer $token"});
      if (res.statusCode == 200) {
        setState(() { uploads = jsonDecode(res.body)["uploads"]; loading = false; });
      } else {
        setState(() { error = "Failed to load history (${res.statusCode})"; loading = false; });
      }
    } catch (e) {
      setState(() { error = "$e"; loading = false; });
    }
  }

  // Formats a video event's time using timestamp_sec if the backend sends it,
  // otherwise falls back to a raw frame number so nothing breaks either way.
  String _eventTime(Map ev) {
    final ts = ev["timestamp_sec"];
    if (ts != null) {
      final secs = (ts as num).toDouble();
      final m = (secs ~/ 60).toString().padLeft(2, '0');
      final s = (secs % 60).toStringAsFixed(0).padLeft(2, '0');
      return "$m:$s";
    }
    final frame = ev["frame"];
    return frame != null ? "frame $frame" : "";
  }

  // Builds a road-image-style narrative (risk level, summary, factors,
  // suggestions) for a video result purely from the counts already in
  // result_json - no backend change needed.
  Map<String, dynamic> _videoAnalysis(Map result) {
    final triple = (result['triple_riding_events'] as List? ?? []).length;
    final wrong = (result['wrong_way_events'] as List? ?? []).length;
    final amb = (result['ambulance_events'] as List? ?? []).length;
    final noHelmet = (result['no_helmet_count'] ?? 0) as int;
    final plates = (result['plates'] as List? ?? []).length;
    final vehicles = (result['max_vehicles'] ?? 0) as int;

    final factors = <String>[];
    if (triple > 0) factors.add("$triple triple-riding incident(s) detected");
    if (wrong > 0) factors.add("$wrong vehicle(s) traveling against the set direction");
    if (noHelmet > 0) factors.add("$noHelmet rider(s) without a helmet");
    if (amb > 0) factors.add("$amb ambulance/emergency vehicle sighting(s)");
    if (factors.isEmpty) factors.add("No traffic violations detected in this footage");

    final suggestions = <String>[];
    if (wrong > 0) suggestions.add("Review flagged wrong-way vehicles and consider signage/enforcement at this stretch");
    if (noHelmet > 0) suggestions.add("Increase helmet-compliance checks for two-wheelers on this route");
    if (triple > 0) suggestions.add("Monitor for repeat triple-riding offenders");
    if (amb > 0) suggestions.add("Confirm right-of-way was given promptly to detected emergency vehicles");
    if (suggestions.isEmpty) suggestions.add("Continue routine monitoring — no corrective action needed");

    final violationScore = (triple * 15 + wrong * 20 + noHelmet * 10 + amb * 0).clamp(0, 100);
    String level;
    if (violationScore == 0) {
      level = "Low";
    } else if (violationScore < 40) {
      level = "Moderate";
    } else {
      level = "High";
    }

    return {
      "level": level,
      "score": violationScore,
      "factors": factors,
      "suggestions": suggestions,
      "summary": "Analyzed footage with a peak of $vehicles vehicle(s) and $plates plate read(s).",
    };
  }

  Widget _eventSection(String title, IconData icon, Color color, List events, String Function(Map) describe) {
    if (events.isEmpty) {
      return ListTile(
        dense: true,
        leading: Icon(icon, color: Colors.grey, size: 20),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
        subtitle: const Text("None detected"),
      );
    }
    return ExpansionTile(
      leading: Icon(icon, color: color, size: 20),
      title: Text("$title  (${events.length})", style: const TextStyle(fontWeight: FontWeight.w600)),
      children: events.map<Widget>((e) {
        final ev = Map<String, dynamic>.from(e);
        return ListTile(
          dense: true,
          leading: const Icon(Icons.schedule, size: 16),
          title: Text(describe(ev)),
          trailing: Text(_eventTime(ev), style: const TextStyle(fontFeatures: [FontFeature.tabularFigures()])),
        );
      }).toList(),
    );
  }

  void openDetail(Map u) {
    final result = jsonDecode(u["result_json"]);
    final isVideo = u["upload_type"] == "video";
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      builder: (context) => DraggableScrollableSheet(
        initialChildSize: 0.75,
        maxChildSize: 0.95,
        expand: false,
        builder: (context, scrollController) => Padding(
          padding: const EdgeInsets.all(16),
          child: ListView(
            controller: scrollController,
            children: [
              Text(u["filename"] ?? "Untitled", style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
              const SizedBox(height: 4),
              Text(
                DateTime.fromMillisecondsSinceEpoch((u["created_at"] * 1000).round()).toLocal().toString().split('.')[0],
                style: const TextStyle(fontSize: 12, color: Colors.grey),
              ),
              const SizedBox(height: 16),

              if (isVideo) ...[
                // ---- violation banner ----
                Builder(builder: (context) {
                  final triple = (result['triple_riding_events'] as List? ?? []).length;
                  final wrong = (result['wrong_way_events'] as List? ?? []).length;
                  final amb = (result['ambulance_events'] as List? ?? []).length;
                  final noHelmet = (result['no_helmet_count'] ?? 0) as int;
                  final totalViolations = triple + wrong + amb + noHelmet;
                  final clean = totalViolations == 0;
                  return Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(14),
                    margin: const EdgeInsets.only(bottom: 14),
                    decoration: BoxDecoration(
                      color: (clean ? Colors.green : Colors.redAccent).withOpacity(0.08),
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Row(children: [
                      Icon(clean ? Icons.check_circle : Icons.warning_amber_rounded,
                          color: clean ? Colors.green : Colors.redAccent),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          clean ? "No violations detected" : "$totalViolations violation(s) flagged",
                          style: TextStyle(
                            fontWeight: FontWeight.bold, fontSize: 15,
                            color: clean ? Colors.green.shade800 : Colors.redAccent.shade700,
                          ),
                        ),
                      ),
                    ]),
                  );
                }),

                // ---- road-image-style narrative analysis ----
                Builder(builder: (context) {
                  final a = _videoAnalysis(result);
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text("Risk Level: ${a['level']} (${a['score']}/100)",
                          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                      const SizedBox(height: 6),
                      Text(a['summary'], style: TextStyle(fontSize: 13, color: Colors.grey.shade700)),
                      const SizedBox(height: 10),
                      const Text("Factors:", style: TextStyle(fontWeight: FontWeight.bold)),
                      ...List<String>.from(a['factors']).map((f) => Text("• $f")),
                      const SizedBox(height: 8),
                      const Text("Suggestions:", style: TextStyle(fontWeight: FontWeight.bold)),
                      ...List<String>.from(a['suggestions']).map((s) => Text("• $s")),
                      const SizedBox(height: 14),
                      const Divider(),
                    ],
                  );
                }),

                // ---- stat tiles ----
                kStatTile(Icons.directions_car, "Peak vehicles", "${result['max_vehicles'] ?? 0}", kAccent),
                kStatTile(Icons.pin, "Plates read", "${(result['plates'] as List? ?? []).length}", Colors.purple),
                kStatTile(Icons.groups, "Triple-riding events", "${(result['triple_riding_events'] as List? ?? []).length}", Colors.deepOrange),
                kStatTile(Icons.signpost, "Wrong-way events", "${(result['wrong_way_events'] as List? ?? []).length}", Colors.redAccent),
                kStatTile(Icons.local_hospital, "Ambulance detections", "${(result['ambulance_events'] as List? ?? []).length}", Colors.teal),
                if (result['no_helmet_count'] != null)
                  kStatTile(Icons.sports_motorsports, "No-helmet riders", "${result['no_helmet_count']}", Colors.brown),

                const SizedBox(height: 8),
                const Divider(),

                // ---- timestamped event breakdown ----
                _eventSection("Triple-riding", Icons.report, Colors.red,
                    result['triple_riding_events'] as List? ?? [],
                    (ev) => "${ev['riders'] ?? '?'} riders"),
                _eventSection("Wrong-way", Icons.turn_slight_right, Colors.orange,
                    result['wrong_way_events'] as List? ?? [],
                    (ev) => "vehicle #${ev['track_id']}"),
                _eventSection("Ambulance", Icons.local_hospital, Colors.teal,
                    result['ambulance_events'] as List? ?? [],
                    (ev) => "matched \"${ev['matched'] ?? ''}\""),

                if ((result['plates'] as List? ?? []).isNotEmpty) ...[
                  const Divider(),
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 8),
                    child: Text("Plates read", style: TextStyle(fontWeight: FontWeight.w600)),
                  ),
                  Wrap(spacing: 8, runSpacing: 8, children: [
                    for (final p in (result['plates'] as List))
                      Chip(label: Text("$p")),
                  ]),
                ],
                const SizedBox(height: 16),
                ElevatedButton.icon(
                  onPressed: () => launchUrl(Uri.parse("$baseUrl/download-annotated-video/${u['id']}"), mode: LaunchMode.externalApplication),
                  icon: const Icon(Icons.play_circle_outline),
                  label: const Text("Open Annotated Video"),
                ),
              ] else ...[
                // Road-image analytics — unchanged, as requested.
                Text("Risk level: ${result['risk_level']} (${result['risk_score']}/100)",
                    style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                const SizedBox(height: 12),
                const Text("Factors:", style: TextStyle(fontWeight: FontWeight.bold)),
                ...List<String>.from(result['contributing_factors']).map((f) => Text("• $f")),
                const SizedBox(height: 8),
                const Text("Suggestions:", style: TextStyle(fontWeight: FontWeight.bold)),
                ...List<String>.from(result['suggestions']).map((s) => Text("• $s")),
              ],
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (loading) return const Center(child: CircularProgressIndicator());
    if (error != null) return Center(child: Text(error!));
    if (uploads.isEmpty) return const Center(child: Text("No uploads yet — analyze a video or photo first."));

    return RefreshIndicator(
      onRefresh: load,
      child: ListView.builder(
        itemCount: uploads.length,
        itemBuilder: (context, i) {
          final u = uploads[i];
          final date = DateTime.fromMillisecondsSinceEpoch((u["created_at"] * 1000).round());
          return ListTile(
            leading: Icon(u["upload_type"] == "video" ? Icons.videocam : Icons.image),
            title: Text(u["filename"] ?? u["upload_type"]),
            subtitle: Text("${u["upload_type"]} • ${date.toLocal()}".split('.')[0]),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => openDetail(u),
          );
        },
      ),
    );
  }
}
