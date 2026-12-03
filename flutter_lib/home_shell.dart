import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'main.dart' show baseUrl;
import 'auth_service.dart';
import 'login_screen.dart';
import 'road_check_screen.dart';
import 'video_check_screen.dart';
import 'history_screen.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});
  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int tabIndex = 0;
  bool backendUp = false;
  bool checked = false;

  @override
  void initState() {
    super.initState();
    checkBackend();
  }

  Future<void> checkBackend() async {
    try {
      final res = await http.get(Uri.parse("$baseUrl/ping")).timeout(const Duration(seconds: 4));
      setState(() { backendUp = res.statusCode == 200; checked = true; });
    } catch (_) {
      setState(() { backendUp = false; checked = true; });
    }
  }

  Widget statusDot(String label, bool ok) {
    return Row(mainAxisSize: MainAxisSize.min, children: [
      Icon(Icons.circle, size: 10, color: ok ? Colors.green : Colors.red),
      const SizedBox(width: 4),
      Text(label, style: const TextStyle(fontSize: 12)),
      const SizedBox(width: 12),
    ]);
  }

  Widget currentPage() {
    switch (tabIndex) {
      case 0: return const VideoCheckScreen();
      case 1: return const RoadCheckScreen();
      case 2: return HistoryScreen(key: UniqueKey());
      default: return const VideoCheckScreen();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Smart Traffic Monitoring"),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () async {
              await AuthService.logout();
              if (mounted) Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => const LoginScreen()));
            },
          ),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(28),
          child: Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
              statusDot("Backend", backendUp),
              statusDot("Database", backendUp),
              statusDot("App", true),
            ]),
          ),
        ),
      ),
      body: currentPage(),
      bottomNavigationBar: NavigationBar(
        selectedIndex: tabIndex,
        onDestinationSelected: (i) => setState(() => tabIndex = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.videocam), label: "Video"),
          NavigationDestination(icon: Icon(Icons.image), label: "Road"),
          NavigationDestination(icon: Icon(Icons.history), label: "History"),
        ],
      ),
    );
  }
}