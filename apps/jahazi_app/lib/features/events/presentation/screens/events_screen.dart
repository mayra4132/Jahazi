import 'package:flutter/material.dart';

class EventsScreen extends StatelessWidget {
  const EventsScreen({super.key});

  static const List<_EventItem> _events = <_EventItem>[
    _EventItem(
      title: 'Zanzibar Cultural Festival',
      date: '12 September 2026',
      location: 'Stone Town',
      description:
          'A celebration of local music, food, art, and cultural traditions.',
    ),
    _EventItem(
      title: 'Forodhani Food Night',
      date: '18 September 2026',
      location: 'Forodhani Gardens',
      description:
          'An evening event featuring local street food and waterfront activities.',
    ),
    _EventItem(
      title: 'Island Arts Weekend',
      date: '26 September 2026',
      location: 'Zanzibar City',
      description:
          'A weekend showcasing local artists, performances, and creative workshops.',
    ),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Events & Festivals'),
      ),
      body: ListView.separated(
        padding: const EdgeInsets.all(16),
        itemCount: _events.length,
        separatorBuilder: (context, index) => const SizedBox(height: 12),
        itemBuilder: (context, index) {
          final _EventItem event = _events[index];

          return Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    event.title,
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      const Icon(Icons.calendar_today_outlined, size: 18),
                      const SizedBox(width: 8),
                      Text(event.date),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Row(
                    children: [
                      const Icon(Icons.location_on_outlined, size: 18),
                      const SizedBox(width: 8),
                      Text(event.location),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Text(event.description),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}

class _EventItem {
  const _EventItem({
    required this.title,
    required this.date,
    required this.location,
    required this.description,
  });

  final String title;
  final String date;
  final String location;
  final String description;
}