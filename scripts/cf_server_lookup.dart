import 'dart:async';

class CfLookupCancelled implements Exception {}

/// A lookup only consumes a complete response for both namespaced candidates.
/// The native presence queue may be busy with recent peers, so retry while waiting.
class CfServerLookup {
  final void Function(void Function(Map<String, dynamic>)) subscribe;
  final void Function() unsubscribe;
  final Future<void> Function(List<String>) query;
  final Duration timeout;
  final Duration retryInterval;
  Completer<List<String>>? _pending;
  Timer? _deadline;
  Timer? _retry;

  CfServerLookup({required this.subscribe, required this.unsubscribe,
    required this.query, this.timeout = const Duration(seconds: 30),
    this.retryInterval = const Duration(seconds: 2)});

  Future<List<String>> find(String numericId) async {
    if (!RegExp(r'^\d+$').hasMatch(numericId)) throw ArgumentError('ID inválido');
    if (_pending != null) throw StateError('Consulta em andamento');
    final pending = Completer<List<String>>();
    _pending = pending;
    final candidates = [numericId, '$numericId@novo'];
    Set<String> split(dynamic value) => value is String
        ? value.split(',').where((id) => id.isNotEmpty).toSet() : <String>{};
    try {
      subscribe((event) {
        if (pending.isCompleted) return;
        final online = split(event['onlines']);
        final offline = split(event['offlines']);
        if (candidates.every((id) => online.contains(id) || offline.contains(id))) {
          pending.complete([
            if (online.contains(candidates[1])) 'novo',
            if (online.contains(candidates[0])) 'antigo',
          ]);
        }
      });
      void send() {
        if (!pending.isCompleted) {
          unawaited(Future<void>.sync(() => query(candidates)).catchError((Object _) {
            // Retry transient bridge/queue failures within the same deadline.
          }));
        }
      }
      _deadline = Timer(timeout, () {
        if (!pending.isCompleted) pending.completeError(TimeoutException('Consulta dos servidores indisponível'));
      });
      _retry = Timer.periodic(retryInterval, (_) => send());
      send();
      return await pending.future;
    } finally {
      _deadline?.cancel();
      _retry?.cancel();
      unsubscribe();
      _pending = null;
    }
  }

  void cancel() {
    final pending = _pending;
    if (pending != null && !pending.isCompleted) pending.completeError(CfLookupCancelled());
  }
}
