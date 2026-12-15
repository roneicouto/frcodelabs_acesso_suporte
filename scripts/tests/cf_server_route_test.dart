import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import '../../upstream/flutter/lib/cf_server_route.dart';
import '../../upstream/flutter/lib/cf_servers.dart';

void main() {
  test('old bare IDs keep their namespace and new IDs remain distinct', () {
    expect(CfServerRoute.connectionId('123 456 789', 'antigo'), '123456789');
    expect(CfServerRoute.connectionId('123 456 789', 'novo'), '123456789@novo');
    expect(CfServerRoute.serverForId('123456789'), 'antigo');
    expect(CfServerRoute.serverForId('123456789@novo'), 'novo');
    expect(CfServerRoute.peerLabel('123456789', 'Financeiro'), 'Financeiro · Antigo');
    expect(CfServerRoute.peerLabel('123456789@novo', 'Financeiro'), 'Financeiro · Novo');
    expect(CfServerRoute.connectionId('123456789@novo', 'antigo'), '123456789@novo');
    expect(CfServerRoute.connectionId('123456789@novo', 'antigo', changeServer: true), '123456789');
    expect(CfServerRoute.connectionId('123456789/r', 'novo'), '123456789/r@novo');
    expect(CfServerRoute.connectionId('', 'novo'), '');
    expect(CfServerRoute.connectionId('123@unknown.invalid', 'novo'), '123@unknown.invalid');
  });

  testWidgets('Full selector changes only the chosen destination and fits its card', (tester) async {
    var selected = 'novo';
    await tester.pumpWidget(MaterialApp(theme: ThemeData.dark(), home: Scaffold(body:
      StatefulBuilder(builder: (context, update) => Center(child: SizedBox(width: 280,
        child: CfServerSelector(value: selected, onChanged: (value) => update(() { selected = value; }))))))));
    expect(find.text('Servidor do cliente'), findsOneWidget);
    await tester.tap(find.text('Novo'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Antigo').last);
    await tester.pumpAndSettle();
    expect(selected, 'antigo');
    expect(tester.takeException(), isNull);
  });
}
