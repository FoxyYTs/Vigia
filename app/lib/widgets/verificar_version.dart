import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../data/api/vigia_api.dart';

const _urlPlay = 'https://play.google.com/store/apps/details?id=com.vigia.foxyyts';

/// `true` si [actual] es anterior a [minima] (semver, sin el `+build`).
bool esVersionVieja(String actual, String minima) {
  List<int> partes(String v) => [for (final p in v.split('+').first.split('.')) int.tryParse(p) ?? 0];
  final a = partes(actual), m = partes(minima);
  for (var i = 0; i < 3; i++) {
    final x = i < a.length ? a[i] : 0, y = i < m.length ? m[i] : 0;
    if (x != y) return x < y;
  }
  return false;
}

/// Si el servidor ya no acepta esta versión de la app Android, muestra
/// «Actualiza Vigía» en lugar de la app. En web no aplica: la sirve el mismo
/// servidor, siempre al día. Sin red o con error, deja pasar.
class VerificarVersion extends StatefulWidget {
  const VerificarVersion({super.key, required this.api, required this.child, this.versionActual});

  final VigiaApi api;
  final Widget child;

  /// Para las pruebas; si no, la del paquete instalado.
  final Future<String> Function()? versionActual;

  @override
  State<VerificarVersion> createState() => _VerificarVersionState();
}

class _VerificarVersionState extends State<VerificarVersion> {
  bool _vieja = false;

  @override
  void initState() {
    super.initState();
    if (!kIsWeb || widget.versionActual != null) _comprobar();
  }

  Future<void> _comprobar() async {
    try {
      final minima = await widget.api.versionMinima();
      final actual = await (widget.versionActual ?? () async => (await PackageInfo.fromPlatform()).version)();
      if (mounted && esVersionVieja(actual, minima)) setState(() => _vieja = true);
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) => _vieja ? const _Actualizar() : widget.child;
}

class _Actualizar extends StatelessWidget {
  const _Actualizar();

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(32),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.system_update, size: 64, color: tema.colorScheme.primary),
                const SizedBox(height: 16),
                Text('Actualiza Vigía', style: tema.textTheme.headlineSmall, textAlign: TextAlign.center),
                const SizedBox(height: 8),
                const Text(
                  'Esta versión ya no funciona con el servidor. Instala la última desde Google Play para seguir recibiendo los focos y las alertas.',
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 24),
                FilledButton.icon(
                  onPressed: () => launchUrl(Uri.parse(_urlPlay), mode: LaunchMode.externalApplication),
                  icon: const Icon(Icons.shop),
                  label: const Text('Actualizar en Google Play'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
