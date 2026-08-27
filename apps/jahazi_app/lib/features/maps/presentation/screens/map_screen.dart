import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

class MapScreen extends StatelessWidget {
  const MapScreen({super.key});

  static const LatLng _zanzibar = LatLng(-6.1659, 39.2026);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Explore Map'),
      ),
      body: FlutterMap(
        options: const MapOptions(
          initialCenter: _zanzibar,
          initialZoom: 12,
        ),
        children: [
          TileLayer(
            urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
            userAgentPackageName: 'com.example.jahazi_app',
          ),
          const MarkerLayer(
            markers: [
              Marker(
                point: _zanzibar,
                width: 48,
                height: 48,
                child: Icon(
                  Icons.location_pin,
                  size: 42,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
