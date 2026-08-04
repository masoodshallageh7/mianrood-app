import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';

import 'bridge/bridge_message.dart';
import 'bridge/native_action_handler.dart';

/// آدرس تولیدیِ وب‌اپ Next.js — تنها چیزی که این اپ نمایش می‌دهد.
/// هیچ HTML/JS داخل اپ کامپایل نشده؛ تمام UI از این URL لود می‌شود.
const String kWebAppUrl = 'https://app.example.com';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp();
  runApp(const HybridShellApp());
}

class HybridShellApp extends StatelessWidget {
  const HybridShellApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      home: const ShellWebView(),
    );
  }
}

class ShellWebView extends StatefulWidget {
  const ShellWebView({super.key});

  @override
  State<ShellWebView> createState() => _ShellWebViewState();
}

class _ShellWebViewState extends State<ShellWebView> {
  late final WebViewController _controller;
  final _actionHandler = NativeActionHandler();

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..addJavaScriptChannel(
        'FlutterBridge',
        onMessageReceived: _onBridgeMessage,
      )
      ..loadRequest(Uri.parse(kWebAppUrl));

    _listenForPushNotifications();
  }

  /// دریافت پیام از وب و اجرای اکشن Native متناظر، سپس ارسال نتیجه به وب.
  void _onBridgeMessage(JavaScriptMessage message) async {
    final parsed = BridgeMessage.fromJsonString(message.message);
    try {
      final result = await _actionHandler.handle(parsed);
      final response = BridgeResponse(requestId: parsed.requestId, payload: result);
      await _controller.runJavaScript(response.toJsInjection());
    } catch (error) {
      final response = BridgeResponse(
        requestId: parsed.requestId,
        payload: {'error': error.toString()},
      );
      await _controller.runJavaScript(response.toJsInjection());
    }
  }

  void _listenForPushNotifications() {
    FirebaseMessaging.onMessage.listen((message) {
      // نمونه: می‌توانید اینجا یک نوتیفیکیشن محلی نمایش دهید یا
      // مستقیم به یک مسیر خاص در WebView هدایت کنید.
    });

    FirebaseMessaging.onMessageOpenedApp.listen((message) {
      final route = message.data['route'];
      if (route != null) {
        _controller.loadRequest(Uri.parse('$kWebAppUrl$route'));
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(child: WebViewWidget(controller: _controller)),
    );
  }
}
