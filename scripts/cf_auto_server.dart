import 'package:flutter/material.dart';
import 'package:flutter_hbb/models/platform_model.dart';
import 'cf_server_lookup.dart';

CfServerLookup cfCreateServerLookup() {
  final listener = 'cf-auto-${UniqueKey()}';
  return CfServerLookup(
    subscribe: (receive) => platformFFI.registerEventHandler(
      'callback_query_onlines', listener, (event) async { receive(event); }),
    unsubscribe: () => platformFFI.unregisterEventHandler('callback_query_onlines', listener),
    query: (ids) => bind.queryOnlines(ids: ids),
  );
}

Future<String?> cfChooseLocatedServer(BuildContext context, List<String> servers) async {
  if (servers.length == 1) return servers.single;
  if (servers.isEmpty) {
    await showDialog<void>(context: context, builder: (dialog) => AlertDialog(
      title: const Text('Computador indisponível'),
      content: const Text('O ID não foi encontrado disponível no servidor novo nem no antigo. Confira o ID e se o cliente está aberto.'),
      actions: [TextButton(onPressed: () => Navigator.pop(dialog), child: const Text('OK'))],
    ));
    return null;
  }
  return showDialog<String>(context: context, builder: (dialog) => AlertDialog(
    title: const Text('ID encontrado nos dois servidores'),
    content: const Text('Escolha o servidor do computador que deseja acessar.'),
    actions: [
      TextButton(onPressed: () => Navigator.pop(dialog), child: const Text('Cancelar')),
      TextButton(onPressed: () => Navigator.pop(dialog, 'antigo'), child: const Text('Antigo')),
      FilledButton(onPressed: () => Navigator.pop(dialog, 'novo'), child: const Text('Novo')),
    ],
  ));
}
