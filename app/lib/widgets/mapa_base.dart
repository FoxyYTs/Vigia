import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_map_vector_tiles/flutter_map_vector_tiles.dart' as vt;

/// Estilo oscuro: Fiord de OpenFreeMap (gratis, sin clave) con las etiquetas
/// ajustadas, dentro del APK para que cargue al instante (lo genera
/// scripts/estilo_mapa_oscuro.py). En claro se queda OpenStreetMap raster:
/// Positron y Bright se veían planos, sin bosques ni ríos (#102).
const _estiloOscuro = 'asset://assets/mapa/fiord.json';

// shortcut: el estilo vive lo que la app (no se libera con dispose); si falla
// la carga, queda el raster hasta reiniciar la app.
Future<vt.Style?>? _oscuro;

/// Empieza a cargar el estilo oscuro desde el arranque, para que el mapa claro
/// no aparezca un instante antes del oscuro.
void precargarMapaOscuro() => _estilo();

Future<vt.Style?> _estilo() => _oscuro ??= vt.StyleReader(
  uri: _estiloOscuro,
  language: 'es',
).read().then<vt.Style?>((e) => e, onError: (_) => null);

/// Mapa base: OpenStreetMap raster en claro y Fiord vectorial en oscuro.
/// Mientras carga el estilo oscuro, o si falla, también OpenStreetMap.
class MapaBase extends StatelessWidget {
  const MapaBase({super.key});

  static final _osm = TileLayer(
    urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    userAgentPackageName: 'com.vigia.foxyyts',
  );

  /// `--dart-define=MAPA_RASTER=true`: solo OpenStreetMap raster (para comparar).
  static const _soloRaster = bool.fromEnvironment('MAPA_RASTER');

  @override
  Widget build(BuildContext context) =>
      _soloRaster || Theme.of(context).brightness == Brightness.light
      ? _osm
      : FutureBuilder(
          future: _estilo(),
          builder: (context, s) {
            final e = s.data;
            if (e == null) return _osm;
            return vt.VectorTileLayer(
              theme: e.theme,
              tileProviders: e.providers,
              rasterSources: e.rasterSources,
              sprites: e.sprites,
              glyphs: e.glyphs,
            );
          },
        );
}
