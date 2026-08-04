import 'dart:convert';

/// نمایش یک پیام دریافتی از وب (Next.js) به سمت Flutter.
/// قرارداد پیام: {"action": "...", "requestId": "...", "payload": {...}}
class BridgeMessage {
  final String action;
  final String requestId;
  final Map<String, dynamic> payload;

  BridgeMessage({
    required this.action,
    required this.requestId,
    required this.payload,
  });

  factory BridgeMessage.fromJsonString(String raw) {
    final decoded = jsonDecode(raw) as Map<String, dynamic>;
    return BridgeMessage(
      action: decoded['action'] as String,
      requestId: decoded['requestId'] as String,
      payload: (decoded['payload'] as Map<String, dynamic>?) ?? {},
    );
  }
}

/// پاسخ Flutter که با فراخوانی window.receiveFromNative(...) در وب اجرا می‌شود.
class BridgeResponse {
  final String requestId;
  final Object? payload;

  BridgeResponse({required this.requestId, required this.payload});

  /// اسکریپت جاوااسکریپتی که باید با evaluateJavascript روی WebView اجرا شود.
  String toJsInjection() {
    final json = jsonEncode({'requestId': requestId, 'payload': payload});
    return 'window.receiveFromNative($json);';
  }
}
