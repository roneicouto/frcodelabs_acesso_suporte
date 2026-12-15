import 'package:flutter/material.dart';

class CfServerSelector extends StatelessWidget {
  final String value;
  final ValueChanged<String> onChanged;
  const CfServerSelector({super.key, required this.value, required this.onChanged});

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: DropdownButtonFormField<String>(
      value: value,
      decoration: const InputDecoration(labelText: 'Servidor do cliente', isDense: true,
        border: OutlineInputBorder()),
      items: const [
        DropdownMenuItem(value: 'novo', child: Text('Novo')),
        DropdownMenuItem(value: 'antigo', child: Text('Antigo')),
      ],
      onChanged: (next) { if (next != null) onChanged(next); },
    ),
  );
}
