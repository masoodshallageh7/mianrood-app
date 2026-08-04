import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:geolocator/geolocator.dart';
import 'package:image_picker/image_picker.dart';
import 'package:file_picker/file_picker.dart';
import 'dart:convert';
import 'dart:io';

import 'bridge_message.dart';

/// نگاشت هر `action` دریافتی از وب به پیاده‌سازی واقعی Native.
/// افزودن قابلیت جدید یعنی فقط یک `case` جدید اینجا اضافه شود؛
/// وب و پروتکل Bridge نیازی به تغییر ندارند.
class NativeActionHandler {
  Future<Object?> handle(BridgeMessage message) async {
    switch (message.action) {
      case 'getLocation':
        return _getLocation();
      case 'takePhoto':
        return _takePhoto();
      case 'pickFile':
        return _pickFile();
      case 'registerFcmToken':
        return _registerFcmToken();
      default:
        throw UnimplementedError('اکشن ناشناخته: ${message.action}');
    }
  }

  Future<Map<String, double>> _getLocation() async {
    final permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      await Geolocator.requestPermission();
    }
    final position = await Geolocator.getCurrentPosition();
    return {'lat': position.latitude, 'lng': position.longitude};
  }

  Future<Map<String, String>?> _takePhoto() async {
    final picker = ImagePicker();
    final photo = await picker.pickImage(source: ImageSource.camera);
    if (photo == null) return null;
    final bytes = await photo.readAsBytes();
    return {'base64': base64Encode(bytes)};
  }

  Future<Map<String, String>?> _pickFile() async {
    final result = await FilePicker.platform.pickFiles();
    if (result == null || result.files.single.path == null) return null;
    final path = result.files.single.path!;
    return {'path': path, 'name': File(path).uri.pathSegments.last};
  }

  Future<Map<String, String>> _registerFcmToken() async {
    final token = await FirebaseMessaging.instance.getToken();
    return {'token': token ?? ''};
  }
}
