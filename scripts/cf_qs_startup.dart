import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_hbb/models/platform_model.dart';

class CfQsStartup {
  static final state = ValueNotifier<Map<String, dynamic>>({
    'start_with_windows': true, 'start_minimized': true, 'ready': false,
  });
  static bool _initialized = false;
  static bool _busy = false;
  static bool get supported => Platform.isWindows &&
      bind.mainGetBuildinOption(key: 'cf-profile') == 'qs';

  static Future<void> _read() async {
    final raw = await bind.mainGetCommon(key: 'cf-qs-startup');
    final value = jsonDecode(raw) as Map<String, dynamic>;
    state.value = {...value, 'ready': true};
  }

  static Future<bool> initializeMainWindow() async {
    if (!supported) return false;
    if (!_initialized) {
      _initialized = true;
      try {
        await bind.mainSetCommon(key: 'cf-qs-startup-init', value: '');
        await _read();
      } catch (_) {
        state.value = {...state.value, 'ready': true,
          'error': 'Não foi possível carregar as opções de inicialização.'};
      }
    }
    return state.value['installed'] != true &&
        state.value['windows_startup'] == true && state.value['start_minimized'] != false;
  }

  static Future<bool> hideToTray() async {
    try {
      await bind.mainSetCommon(key: 'cf-qs-tray-hide', value: '');
      await _read();
      return state.value['tray_active'] == true;
    } catch (_) {
      state.value = {...state.value, 'ready': true,
        'error': 'Não foi possível iniciar na bandeja. A janela permanecerá aberta.'};
      return false;
    }
  }

  static Future<void> set(String key, bool value) async {
    if (_busy) return;
    _busy = true;
    state.value = {...state.value, 'ready': false};
    try {
      await bind.mainSetCommon(key: 'cf-qs-startup-set', value: jsonEncode({key: value}));
      await _read();
    } catch (_) {
      state.value = {...state.value, 'ready': true,
        'error': 'Não foi possível salvar a opção de inicialização.'};
    } finally { _busy = false; }
  }

  static Future<void> install(BuildContext context) async {
    final repairing = state.value['installed'] == true;
    final accepted = await showDialog<bool>(context: context, builder: (dialog) => AlertDialog(
      title: Text(repairing ? 'Reparar serviço do QS?' : 'Instalar QS neste computador?'),
      content: Text(repairing
        ? 'O serviço será registrado e iniciado novamente. O Windows solicitará autorização de administrador e o atendimento poderá ser interrompido.'
        : 'O QS será instalado com serviço do Windows, atalho na área de trabalho e ícone na bandeja. Poderá receber suporte mesmo com a janela fechada, mantendo a senha ou aprovação. O Windows solicitará autorização de administrador. O aplicativo será reaberto e o atendimento atual poderá ser interrompido.'),
      actions: [
        TextButton(onPressed: () => Navigator.pop(dialog, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () => Navigator.pop(dialog, true), child: Text(repairing ? 'Reparar' : 'Instalar')),
      ],
    ));
    if (accepted == true) await set('install', true);
  }
}

class CfQsStartupOptions extends StatefulWidget {
  const CfQsStartupOptions({super.key});
  @override
  State<CfQsStartupOptions> createState() => _CfQsStartupOptionsState();
}

class _CfQsStartupOptionsState extends State<CfQsStartupOptions> {
  Timer? _timer;
  bool _reading = false;
  @override
  void initState() {
    super.initState();
    _timer = Timer.periodic(const Duration(seconds: 2), (_) async {
      if (!CfQsStartup.supported || _reading || CfQsStartup.state.value['ready'] != true) return;
      _reading = true;
      try { await CfQsStartup._read(); } catch (_) {} finally { _reading = false; }
    });
  }
  @override
  void dispose() { _timer?.cancel(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    if (!CfQsStartup.supported) return const SizedBox.shrink();
    return ValueListenableBuilder<Map<String, dynamic>>(
      valueListenable: CfQsStartup.state,
      builder: (context, value, _) {
        Widget option(String key, String label) => CheckboxListTile(
          value: value[key] != false,
          onChanged: value['ready'] == true ? (checked) => CfQsStartup.set(key, checked ?? false) : null,
          title: Text(label, style: const TextStyle(fontSize: 12)),
          controlAffinity: ListTileControlAffinity.leading,
          contentPadding: EdgeInsets.zero, dense: true,
          visualDensity: VisualDensity.compact,
        );
        return Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (value['installed'] != true) ...[
          option('start_with_windows', 'Iniciar com o Windows'),
          option('start_minimized', 'Iniciar minimizado'),
          const Text('Na bandeja, somente ao iniciar com o Windows.', style: TextStyle(fontSize: 11, color: Colors.grey)),
          if (value['start_with_windows'] != false)
            const Text('Mantenha o portátil nesta pasta.', style: TextStyle(fontSize: 11, color: Colors.grey)),
          ],
          if (value['installed'] == true) ...[
            Text(value['service_running'] == true ? 'QS instalado · Serviço ativo' : 'QS instalado · Serviço parado', style: const TextStyle(fontSize: 12)),
            const Text('Fechar a janela recolhe para a bandeja. O serviço continua ativo.', style: TextStyle(fontSize: 11, color: Colors.grey)),
          ],
          if (value['installed'] != true || value['service_running'] != true)
            OutlinedButton(onPressed: value['ready'] == true && value['installing'] != true
              ? () => CfQsStartup.install(context) : null,
              child: Text(value['installing'] == true ? 'Aguarde a autorização do Windows…'
                : value['installed'] == true ? 'Iniciar / reparar serviço' : 'Instalar QS neste computador')),
          if ((value['install_error'] as String? ?? '').isNotEmpty)
            Text(value['install_error'] as String, style: const TextStyle(fontSize: 11, color: Colors.orangeAccent)),
          if ((value['error'] as String? ?? '').isNotEmpty)
            Text(value['error'] as String, style: const TextStyle(fontSize: 11, color: Colors.orangeAccent)),
        ]);
      },
    );
  }
}
