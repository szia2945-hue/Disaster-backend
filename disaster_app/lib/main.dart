import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:tflite_flutter/tflite_flutter.dart';
import 'package:image/image.dart' as img;

void main() => runApp(MyApp());

class MyApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Disaster AI',
        home: DisasterApp(),
        theme: ThemeData(
          brightness: Brightness.dark,
          primaryColor: Colors.red,
          scaffoldBackgroundColor: Color(0xFF1A1A2E),
        ),
        debugShowCheckedModeBanner: false,
      );
}

class DisasterApp extends StatefulWidget {
  @override
  _DisasterAppState createState() => _DisasterAppState();
}

class _DisasterAppState extends State<DisasterApp> {
  Interpreter? _interpreter;
  List<String> _labels = [];
  File? _image;
  String _result = "Upload or capture an image";
  String _confidence = "";
  String _caption = "";
  String _response = "";
  bool _loading = false;
  bool _modelLoaded = false;
  Color _resultColor = Colors.white;

  // ⬇️ YE HAI WEB APP WALA SAME DATA (Captions & Responses)
  final Map<String, Map<String, String>> disasterDB = {
    'fire': {
      'icon': '🔥',
      'caption':
          '🔥 CRITICAL FIRE DETECTED — Large-scale blaze with rapid spread. Buildings and lives at extreme risk. Immediate evacuation required.',
      'response':
          '🚨 NATIONAL DISASTER declared. All fire brigades, NDMA, and Rescue 1122 have been notified. Mass evacuation orders issued.'
    },
    'flood': {
      'icon': '🌊',
      'caption':
          '🌊 CRITICAL FLOOD — Massive inundation detected. Infrastructure severely compromised. Immediate evacuation of low-lying areas required.',
      'response':
          '🚨 NATIONAL DISASTER declared. NDMA, Pakistan Army, and Navy rescue teams deployed. All flood barriers activated.'
    },
    'earthquake': {
      'icon': '🏚️',
      'caption':
          '🏚️ CRITICAL EARTHQUAKE — Massive structural collapse detected. High casualties expected. Search and rescue operations must begin immediately.',
      'response':
          '🚨 NATIONAL DISASTER declared. Pakistan Army, NDMA, and international rescue teams mobilized. All hospitals on emergency alert.'
    },
    'cyclone': {
      'icon': '🌀',
      'caption':
          '🌀 CRITICAL CYCLONE — Category-level storm system detected. Extreme winds and flooding imminent. Immediate coastal and inland evacuation required.',
      'response':
          '🚨 NATIONAL DISASTER declared. Pakistan Meteorological, NDMA, Navy, and Coast Guards fully activated.'
    },
    'normal': {
      'icon': '✅',
      'caption': '🟢 No disaster detected. Environment appears normal.',
      'response': '✅ System on standby. No emergency response required.'
    }
  };

  @override
  void initState() {
    super.initState();
    _loadModel();
  }

  // ── Model Load ──────────────────────────────────────────────
  void _loadModel() async {
    try {
      String labelsRaw = await rootBundle.loadString('assets/labels.txt');
      _labels = labelsRaw
          .split('\n')
          .map((l) => l.trim())
          .where((l) => l.isNotEmpty)
          .toList();

      _interpreter = await Interpreter.fromAsset('assets/model.tflite');

      setState(() {
        _modelLoaded = true;
        _result = "✅ Model Ready! Select an image.";
        _resultColor = Colors.greenAccent;
      });
    } catch (e) {
      setState(() {
        _modelLoaded = false;
        _result = "❌ Model Load Failed!\n$e";
        _resultColor = Colors.redAccent;
      });
    }
  }

  // ── Image Pick ──────────────────────────────────────────────
  Future<void> _pickImage(ImageSource source) async {
    try {
      final picker = ImagePicker();
      final picked = await picker.pickImage(source: source, imageQuality: 85);
      if (picked == null) return;

      setState(() {
        _image = File(picked.path);
        _result = "🔍 Analyzing...";
        _confidence = "";
        _caption = "";
        _response = "";
        _resultColor = Colors.white;
        _loading = true;
      });

      await _predict(File(picked.path));
    } catch (e) {
      setState(() {
        _loading = false;
        _result = "❌ Image Error: $e";
        _resultColor = Colors.redAccent;
      });
    }
  }

  // ── Prediction ──────────────────────────────────────────────
  Future<void> _predict(File imageFile) async {
    if (_interpreter == null) {
      setState(() {
        _result = "⚠️ Model not loaded yet!";
        _loading = false;
        _resultColor = Colors.orange;
      });
      return;
    }

    try {
      final rawBytes = await imageFile.readAsBytes();
      img.Image? image = img.decodeImage(rawBytes);
      if (image == null) throw Exception("Image decode failed");

      img.Image resized = img.copyResize(image, width: 224, height: 224);

      var input = List.generate(
        1,
        (i) => List.generate(
          224,
          (y) => List.generate(
            224,
            (x) {
              final pixel = resized.getPixel(x, y);
              return [pixel.r / 255.0, pixel.g / 255.0, pixel.b / 255.0];
            },
          ),
        ),
      );

      var output = List.generate(1, (i) => List.filled(_labels.length, 0.0));

      _interpreter!.run(input, output);

      double maxScore = 0.0;
      int maxIndex = 0;
      for (int i = 0; i < output[0].length; i++) {
        if (output[0][i] > maxScore) {
          maxScore = output[0][i];
          maxIndex = i;
        }
      }

      final percent = (maxScore * 100);
      String label = maxIndex < _labels.length ? _labels[maxIndex] : "Unknown";
      String key = label.toLowerCase().trim();

      // Web app jaisa data dhundo
      String icon = "⚠️";
      String caption = "Disaster detected. Please check dashboard.";
      String response = "Emergency services have been notified.";
      Color resultColor = Colors.redAccent;

      // Check if it's a disaster or normal
      bool isDisaster = false;

      // Apply confidence threshold for disaster detection (e.g. 55% minimum)
      if (percent >= 55.0 && key != 'normal') {
        for (var disaster in disasterDB.keys) {
          if (disaster != 'normal' && key.contains(disaster)) {
            isDisaster = true;
            icon = disasterDB[disaster]!['icon']!;
            caption = disasterDB[disaster]!['caption']!;
            response = disasterDB[disaster]!['response']!;
            break;
          }
        }
      }

      if (!isDisaster) {
        // Normal / Safe
        label = "Normal";
        icon = disasterDB['normal']!['icon']!;
        caption = disasterDB['normal']!['caption']!;
        response = disasterDB['normal']!['response']!;
        resultColor = Colors.greenAccent;
      } else {
        // Badi disaster ke liye red color
        resultColor = Colors.redAccent;
      }

      setState(() {
        _loading = false;
        _result = "$icon $label";
        _confidence = "Confidence: ${percent.toStringAsFixed(1)}%";
        _caption = caption;
        _response = response;
        _resultColor = resultColor;
      });
    } catch (e) {
      setState(() {
        _loading = false;
        _result = "❌ Prediction Error!\n$e";
        _confidence = "";
        _caption = "";
        _response = "";
        _resultColor = Colors.redAccent;
      });
    }
  }

  // ── UI Build ────────────────────────────────────────────────
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Row(children: [
          Icon(Icons.warning_amber_rounded, color: Colors.white),
          SizedBox(width: 8),
          Text("Disaster AI",
              style:
                  TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
        ]),
        backgroundColor: Colors.red[800],
        actions: [
          Padding(
            padding: EdgeInsets.all(12),
            child: Icon(_modelLoaded ? Icons.circle : Icons.circle_outlined,
                color: _modelLoaded ? Colors.greenAccent : Colors.grey,
                size: 14),
          ),
        ],
      ),
      body: SingleChildScrollView(
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Column(
            children: [
              SizedBox(height: 10),
              Container(
                width: double.infinity,
                height: 280,
                decoration: BoxDecoration(
                  color: Color(0xFF16213E),
                  borderRadius: BorderRadius.circular(16),
                  border:
                      Border.all(color: Colors.red.withValues(alpha: 0.5), width: 2),
                ),
                child: _image == null
                    ? Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Icon(Icons.add_photo_alternate_outlined,
                              size: 80, color: Colors.grey[600]),
                          SizedBox(height: 12),
                          Text("No image selected",
                              style: TextStyle(color: Colors.grey[600])),
                        ],
                      )
                    : ClipRRect(
                        borderRadius: BorderRadius.circular(14),
                        child: Image.file(_image!,
                            fit: BoxFit.cover,
                            width: double.infinity,
                            height: 280),
                      ),
              ),
              SizedBox(height: 20),

              // ── RESULT BOX (Web App jaisa hi!) ──
              Container(
                width: double.infinity,
                padding: EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: Color(0xFF16213E),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: _resultColor.withValues(alpha: 0.5)),
                ),
                child: _loading
                    ? Column(children: [
                        CircularProgressIndicator(color: Colors.redAccent),
                        SizedBox(height: 10),
                        Text("Analyzing image...",
                            style: TextStyle(color: Colors.grey)),
                      ])
                    : Column(children: [
                        Text(_result,
                            style: TextStyle(
                                fontSize: 20,
                                fontWeight: FontWeight.bold,
                                color: _resultColor),
                            textAlign: TextAlign.center),
                        if (_confidence.isNotEmpty) ...[
                          SizedBox(height: 6),
                          Text(_confidence,
                              style: TextStyle(
                                  fontSize: 14, color: Colors.grey[400])),
                        ],
                        if (_caption.isNotEmpty) ...[
                          SizedBox(height: 12),
                          Container(
                            padding: EdgeInsets.all(10),
                            decoration: BoxDecoration(
                                color: Colors.white.withValues(alpha: 0.05),
                                borderRadius: BorderRadius.circular(8)),
                            child: Text("📝 $_caption",
                                style: TextStyle(
                                    fontSize: 13, color: Colors.white70),
                                textAlign: TextAlign.center),
                          ),
                        ],
                        if (_response.isNotEmpty) ...[
                          SizedBox(height: 8),
                          Container(
                            padding: EdgeInsets.all(10),
                            decoration: BoxDecoration(
                                color: Colors.blue.withValues(alpha: 0.1),
                                borderRadius: BorderRadius.circular(8)),
                            child: Text("🛟 $_response",
                                style: TextStyle(
                                    fontSize: 13, color: Colors.blueAccent),
                                textAlign: TextAlign.center),
                          ),
                        ],
                      ]),
              ),

              SizedBox(height: 24),

              Row(
                children: [
                  Expanded(
                      child: ElevatedButton.icon(
                    onPressed: _modelLoaded
                        ? () => _pickImage(ImageSource.camera)
                        : null,
                    icon: Icon(Icons.camera_alt),
                    label: Text("Camera"),
                    style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.green[700],
                        foregroundColor: Colors.white,
                        padding: EdgeInsets.symmetric(vertical: 14)),
                  )),
                  SizedBox(width: 12),
                  Expanded(
                      child: ElevatedButton.icon(
                    onPressed: _modelLoaded
                        ? () => _pickImage(ImageSource.gallery)
                        : null,
                    icon: Icon(Icons.photo_library),
                    label: Text("Gallery"),
                    style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.orange[700],
                        foregroundColor: Colors.white,
                        padding: EdgeInsets.symmetric(vertical: 14)),
                  )),
                ],
              ),

              SizedBox(height: 16),

              Container(
                padding: EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                    color: Colors.green.withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(20),
                    border: Border.all(color: Colors.green.withValues(alpha: 0.3))),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.offline_bolt,
                        color: Colors.greenAccent, size: 14),
                    SizedBox(width: 6),
                    Text("100% OFFLINE — No Internet Needed",
                        style:
                            TextStyle(color: Colors.greenAccent, fontSize: 12)),
                  ],
                ),
              ),
              SizedBox(height: 20),
            ],
          ),
        ),
      ),
    );
  }
}
