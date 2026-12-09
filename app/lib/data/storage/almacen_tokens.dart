import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../models/usuario.dart';

/// Dónde se guardan los tokens JWT. Es una abstracción para que los tests
/// usen [AlmacenTokensMemoria] sin depender de los plugins de la plataforma.
abstract class AlmacenTokens {
  Future<Tokens?> leer();
  Future<void> guardar(Tokens tokens);
  Future<void> borrar();
}

/// Keystore en Android. En web, `sessionStorage` cifrado con WebCrypto: la
/// clave de cifrado queda al lado, así que el cifrado no protege de un XSS
/// (eso lo hace la CSP); `sessionStorage` solo acota el robo a la pestaña
/// abierta. Al cerrarla hay que volver a iniciar sesión (#31).
class AlmacenTokensSeguro implements AlmacenTokens {
  AlmacenTokensSeguro([FlutterSecureStorage? storage])
      : _storage = storage ?? const FlutterSecureStorage(webOptions: WebOptions(useSessionStorage: true));

  static const _claveAccess = 'vigia_access';
  static const _claveRefresh = 'vigia_refresh';

  final FlutterSecureStorage _storage;

  @override
  Future<Tokens?> leer() async {
    if (kIsWeb) await _borrarHeredado();
    try {
      final access = await _storage.read(key: _claveAccess);
      final refresh = await _storage.read(key: _claveRefresh);
      if (access == null || refresh == null) return null;
      return Tokens(access: access, refresh: refresh);
    } catch (_) {
      // Almacén corrupto o clave de cifrado perdida: se trata como sin sesión.
      await borrar();
      return null;
    }
  }

  @override
  Future<void> guardar(Tokens tokens) async {
    await _storage.write(key: _claveAccess, value: tokens.access);
    await _storage.write(key: _claveRefresh, value: tokens.refresh);
  }

  @override
  Future<void> borrar() async {
    await _storage.delete(key: _claveAccess);
    await _storage.delete(key: _claveRefresh);
  }

  /// Hasta la 0.8 la web guardaba los tokens en `localStorage`.
  static const _heredadoWeb = FlutterSecureStorage();

  Future<void> _borrarHeredado() async {
    try {
      await _heredadoWeb.delete(key: _claveAccess);
      await _heredadoWeb.delete(key: _claveRefresh);
    } catch (_) {}
  }
}

class AlmacenTokensMemoria implements AlmacenTokens {
  Tokens? _tokens;

  @override
  Future<Tokens?> leer() async => _tokens;

  @override
  Future<void> guardar(Tokens tokens) async => _tokens = tokens;

  @override
  Future<void> borrar() async => _tokens = null;
}
