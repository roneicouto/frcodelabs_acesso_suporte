import 'package:flutter/material.dart';

class CfServerSelector extends StatelessWidget {
  final String value;
  final ValueChanged<String> onChanged;
  final bool busy;
  final VoidCallback? onCancel;
  const CfServerSelector({super.key, required this.value, required this.onChanged,
    this.busy = false, this.onCancel});

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [DropdownButtonFormField<String>(
      value: value,
      decoration: const InputDecoration(labelText: 'Servidor do cliente', isDense: true,
        border: OutlineInputBorder()),
      items: const [
        DropdownMenuItem(value: 'auto', child: Text('Automático')),
        DropdownMenuItem(value: 'novo', child: Text('Novo')),
        DropdownMenuItem(value: 'antigo', child: Text('Antigo')),
      ],
      onChanged: busy ? null : (next) { if (next != null) onChanged(next); },
    ),
      if (busy) ...[
        const SizedBox(height: 8),
        const LinearProgressIndicator(),
        Row(children: [
          const Expanded(child: Text('Procurando nos dois servidores…', style: TextStyle(fontSize: 11))),
          TextButton(onPressed: onCancel, child: const Text('Cancelar')),
        ]),
      ],
    ]),
  );
}
