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
    return state.value['windows_startup'] == true && state.value['start_minimized'] != false;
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
}

class CfQsStartupOptions extends StatelessWidget {
  const CfQsStartupOptions({super.key});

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
          option('start_with_windows', 'Iniciar com o Windows'),
          option('start_minimized', 'Iniciar minimizado'),
          const Text('Na bandeja, somente ao iniciar com o Windows.', style: TextStyle(fontSize: 11, color: Colors.grey)),
          if (value['start_with_windows'] != false)
            const Text('Mantenha o portátil nesta pasta.', style: TextStyle(fontSize: 11, color: Colors.grey)),
          if ((value['error'] as String? ?? '').isNotEmpty)
            Text(value['error'] as String, style: const TextStyle(fontSize: 11, color: Colors.orangeAccent)),
        ]);
      },
    );
  }
}
