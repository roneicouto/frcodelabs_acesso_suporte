import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import '../../upstream/flutter/lib/cf_server_lookup.dart';
import '../../upstream/flutter/lib/cf_server_route.dart';
import '../../upstream/flutter/lib/cf_servers.dart';
import '../../upstream/flutter/lib/cf_auto_server.dart';

void main() {
  for (final online in [<String>[], ['123@novo'], ['123'], ['123', '123@novo']]) {
    test('finds exactly the available servers: $online', () async {
      var removed = false;
      late void Function(Map<String, dynamic>) receive;
      final lookup = CfServerLookup(
        subscribe: (callback) => receive = callback,
        unsubscribe: () => removed = true,
        query: (ids) async {
          expect(ids, ['123', '123@novo']);
          receive({'onlines': online.join(','), 'offlines': ids.where((id) => !online.contains(id)).join(',')});
        },
      );
      expect(await lookup.find('123'), [if (online.contains('123@novo')) 'novo', if (online.contains('123')) 'antigo']);
      expect(removed, isTrue);
    });
  }
  test('ignores unrelated and partial status updates; retries a busy queue', () async {
    late void Function(Map<String, dynamic>) receive;
    var attempts = 0;
    final lookup = CfServerLookup(
      subscribe: (callback) => receive = callback, unsubscribe: () {},
      retryInterval: const Duration(milliseconds: 2), timeout: const Duration(seconds: 1),
      query: (ids) async {
        attempts++;
        receive({'onlines': '999', 'offlines': '998'});
        receive({'onlines': '123', 'offlines': ''});
        if (attempts > 1) receive({'onlines': '123@novo', 'offlines': '123'});
      },
    );
    expect(await lookup.find('123'), ['novo']);
    expect(attempts, greaterThan(1));
  });
  test('missing response is a timeout, not an offline result', () async {
    var removed = false;
    final lookup = CfServerLookup(subscribe: (_) {}, unsubscribe: () => removed = true,
      query: (_) async {}, timeout: const Duration(milliseconds: 5));
    await expectLater(lookup.find('123'), throwsA(isA<TimeoutException>()));
    expect(removed, isTrue);
  });
  test('cancellation releases listener and stops retries', () async {
    var calls = 0;
    var removed = false;
    final lookup = CfServerLookup(subscribe: (_) {}, unsubscribe: () => removed = true,
      query: (_) async { calls++; }, retryInterval: const Duration(milliseconds: 2));
    final result = lookup.find('123');
    lookup.cancel();
    await expectLater(result, throwsA(isA<CfLookupCancelled>()));
    final stoppedAt = calls;
    await Future<void>.delayed(const Duration(milliseconds: 8));
    expect(calls, stoppedAt);
    expect(removed, isTrue);
  });
  test('automatic candidates preserve force-relay and explicit server semantics', () {
    expect(CfServerRoute.probeId('123 456/r'), '123456');
    expect(CfServerRoute.probeId('123@unknown.invalid'), isNull);
    expect(CfServerRoute.connectionId('123/r', 'novo'), '123/r@novo');
    expect(CfServerRoute.connectionId('123@novo', 'auto', changeServer: true), '123');
    expect(CfServerRoute.matchesPinned('123', '123@novo'), isTrue);
    expect(CfServerRoute.matchesPinned('124', '123@novo'), isFalse);
  });
  testWidgets('automatic option and ambiguous-ID dialog require a deliberate destination', (tester) async {
    String? chosen;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: Builder(builder: (context) => Column(children: [
      CfServerSelector(value: 'auto', onChanged: (_) {}),
      TextButton(onPressed: () async { chosen = await cfChooseLocatedServer(context, ['novo', 'antigo']); }, child: const Text('lookup')),
    ])))));
    expect(find.text('Automático'), findsOneWidget);
    await tester.tap(find.text('lookup'));
    await tester.pumpAndSettle();
    expect(find.text('ID encontrado nos dois servidores'), findsOneWidget);
    expect(chosen, isNull);
    await tester.tap(find.widgetWithText(TextButton, 'Antigo'));
    await tester.pumpAndSettle();
    expect(chosen, 'antigo');
  });
}
