import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:vigia_app/data/api/vigia_api.dart';
import 'package:vigia_app/widgets/verificar_version.dart';

VigiaApi _api(String minima) => VigiaApi(
      baseUrl: Uri.parse('https://vigia.test/api/'),
      cliente: MockClient((r) async {
        expect(r.url.path, '/api/app/version/');
        return http.Response(jsonEncode({'version_minima': minima}), 200, headers: {'content-type': 'application/json'});
      }),
    );

Future<void> _montar(WidgetTester t, VigiaApi api, String actual) async {
  await t.pumpWidget(MaterialApp(
    home: VerificarVersion(api: api, versionActual: () async => actual, child: const Text('app')),
  ));
  await t.pumpAndSettle();
}

void main() {
  test('compara versiones semver sin el build', () {
    expect(esVersionVieja('0.8.1', '0.9.0'), isTrue);
    expect(esVersionVieja('0.9.0', '0.9.0'), isFalse);
    expect(esVersionVieja('0.10.0', '0.9.0'), isFalse);
    expect(esVersionVieja('1.0.0+12', '0.0.0'), isFalse);
    expect(esVersionVieja('0.9', '0.9.1'), isTrue);
  });

  testWidgets('con una versión vieja pide actualizar', (t) async {
    await _montar(t, _api('0.9.0'), '0.8.1');
    expect(find.text('Actualiza Vigía'), findsOneWidget);
    expect(find.text('app'), findsNothing);
  });

  testWidgets('con la versión al día muestra la app', (t) async {
    await _montar(t, _api('0.9.0'), '0.9.0');
    expect(find.text('app'), findsOneWidget);
  });

  testWidgets('si el servidor falla, deja pasar', (t) async {
    final api = VigiaApi(baseUrl: Uri.parse('https://vigia.test/api/'), cliente: MockClient((_) async => http.Response('', 500)));
    await _montar(t, api, '0.1.0');
    expect(find.text('app'), findsOneWidget);
  });
}
