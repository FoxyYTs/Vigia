# Vigía

Sistema de alerta temprana para la detección y notificación de incendios forestales en Colombia.
Integra datos satelitales (NASA FIRMS, INPE QUEIMADAS), históricos de deforestación e incendios
(IDEAM, UNGRD) y un modelo de aprendizaje automático que identifica zonas de incendio recurrente,
para notificar oportunamente a entidades públicas y ciudadanos.

Proyecto Integrador — Ingeniería Informática, Politécnico Colombiano Jaime Isaza Cadavid (2026-2).
Desarrollo individual (José Andrés Daza Gallego).

## Stack

- **Backend:** Django REST Framework, PostgreSQL + PostGIS, Celery + Celery Beat, Redis,
  simplejwt
- **Aprendizaje automático:** pandas, scikit-learn
- **Frontend / Móvil:** Flutter (web y móvil desde el mismo código)
- **Infraestructura:** Docker Compose, Nginx, Cloudflare Tunnel
- **Notificaciones:** bot de Telegram (3 canales)
- **Pruebas y calidad:** pytest (con PostGIS real), ruff, flutter_test y GitHub Actions

## Estructura

```
.
├── backend/           # Django REST Framework
│   ├── config/         # settings (base/local/production), celery.py, urls.py
│   └── apps/           # usuarios · satelital · historico · prediccion ·
│                        # reportes · alertas · notificaciones · administracion
├── app/                # Flutter web y Android (ver app/README.md)
├── nginx/              # reverse proxy + estáticos de Flutter Web
└── docker-compose.yml
```

Cada app de `backend/apps/` corresponde a un bloque del modelo de datos y del diagrama de
clases de servicios del diseño — ver los `models.py` de cada una para la referencia exacta.

## Levantar el entorno

```bash
cp .env.example .env   # y llenar con credenciales reales
(cd app && flutter pub get && flutter build web --release)   # sin esto la web responde 503
docker compose up -d --build --wait
docker compose exec backend python manage.py createsuperuser
docker compose exec backend python manage.py cargar_municipios --ejecutar
```

La API queda en `http://localhost:8080/api/`, el admin de Django en
`http://localhost:8080/admin/`.

También disponible públicamente vía Cloudflare Tunnel: https://vigia.foxyyts.qzz.io

## API

Todo cuelga de `/api/`. Auth con JWT (`Authorization: Bearer <access>`); el token incluye el `rol`.

| Endpoint | Quién | Qué hace |
|---|---|---|
| `POST auth/registro/` | Anónimo | Crea un **ciudadano** (el rol nunca lo elige el cliente) |
| `POST auth/token/`, `auth/token/refresh/` | Anónimo | Login / renovar acceso |
| `GET auth/yo/` | Autenticado | Perfil del usuario |
| `GET municipios/` | Anónimo | Catálogo (`?departamento=`) |
| `GET focos/` | Anónimo | Focos para el mapa: `desde`, `hasta` (48 h por defecto, máx. 31 días), `fuente`, `bbox` |
| `GET focos/ultimo/` | Anónimo | Fecha del foco más reciente cargado (la app arranca el mapa ahí) |
| `GET zonas-recurrentes/` | Anónimo | Zonas de la corrida más reciente del modelo para un mes (`mes=AAAA-MM`, por defecto el primero; `min_puntaje`) |
| `GET zonas-recurrentes/meses/` | Anónimo | Meses que predice la corrida más reciente y sus métricas |
| `GET incendios-reportados/` | Anónimo | Incendios forestales reportados a la UNGRD 2019–2024 (`anio`, `municipio` = código DANE) |
| `GET incendios-reportados/por-municipio/` | Anónimo | Cantidad de incendios y hectáreas por municipio (`anio`) |
| `GET historico/capa/` | Anónimo | Valor por municipio para el mapa (`indicador=incendios_ungrd\|deforestacion_ideam`, `anio`) |
| `GET historico/capa/disponible/` | Anónimo | Años con datos de cada indicador |
| `GET municipios/geometria/` | Anónimo | GeoJSON de los municipios simplificado a ~1 km (en caché) |
| `POST reportes/` (multipart) | Ciudadano | Crea un reporte con foto y las dos ubicaciones |
| `GET reportes/` | Ciudadano (los suyos) / Administrador (los de su jurisdicción) / Staff (todos, solo lectura) | `?estado=` |
| `POST reportes/{id}/validar/`, `rechazar/` | Administrador | 409 si ya estaba resuelto |
| `GET alertas/` | Autenticado | `?tipo=` |
| `GET notificaciones/`, `POST notificaciones/{id}/marcar-leida/` | Autenticado | Solo las propias |

Registro, login y creación de reportes tienen límite de intentos. Un administrador solo ve,
valida y rechaza los reportes cuyo incendio cae en los municipios de su entidad (por ejemplo,
Cornare: 26 municipios del oriente antioqueño). Si no tiene entidad, o si su entidad no tiene
polígonos cargados, se trata como administrador nacional y ve todos.

## Pruebas

```bash
docker compose run --rm -v "$PWD/backend:/app" --user "$(id -u):$(id -g)" -e HOME=/tmp backend \
  sh -c "pip install --user -r requirements/local.txt && python -m pytest && python -m ruff check ."
```

La imagen trae solo las dependencias de producción, por eso se instalan las de desarrollo
dentro del contenedor. La configuración de ruff está en `backend/pyproject.toml`.

## Ramas

GitFlow: `main` solo para releases estables, `develop` como rama de integración,
`feature/<nombre>` para trabajo en curso.

## Estado

Versión 0.8.1 (mejoras para producción en Play: rendimiento del mapa, clústeres, brújula, modo oscuro, recuperar contraseña, skeletons de carga y resumen del bot de Telegram). Lo que ya funciona:

- ✅ `apps/satelital`: `FocoIncendio` + `ClienteNasaFirms` (tiempo real e histórico) +
  `ClienteInpeQueimadas` (WFS, capa `bdqueimadas2:focos` filtrada por Colombia). Probados contra las
  APIs reales y con pruebas sobre PostGIS real. La tarea de Celery `sincronizar_focos` corre cada 3 h
  y cada fuente falla de forma aislada; tras una caída recupera los días perdidos (hasta 30) sin
  disparar alertas por focos viejos.
- ✅ Histórico: `python manage.py cargar_historico_firms` (VIIRS NOAA-20, 2018-04 → hoy, idempotente).
- ✅ Filtro de Colombia: FIRMS se consulta con un rectángulo que incluye países vecinos y mar
  (57 % de los focos caían fuera), así que se descartan al ingerir con un contorno aproximado
  (`apps/satelital/data/`, CC BY 4.0). `depurar_focos_fuera_de_colombia` limpia lo ya cargado.
- ✅ `apps/usuarios`: `Usuario`/`EntidadPublica`/`Municipio` — admin de Django registrado y
  verificado con login real. `python manage.py cargar_municipios --ejecutar` carga los 1.122
  municipios con código DANE y polígono (geoBoundaries + DIVIPOLA, ver `apps/usuarios/data/`)
  y la jurisdicción de Cornare.
- ✅ Modelos de dominio completos, API REST con JWT y permisos por rol (99 % de cobertura en el backend; la app tiene sus propias pruebas en `app/test/`).
- ✅ App Flutter: Mapa Interactivo público con capa de zonas de recurrencia, Iniciar Sesión con
  JWT, reportes ciudadanos (foto con cámara, GPS y pin; validación por el administrador) y panel
  de administración (I6): estadísticas, informes en PDF/Excel/CSV, históricos, bot de Telegram y
  permisos. Ver `app/README.md`.
- ✅ `MotorAlertas` (las 4 condiciones de alerta) y `DespachadorNotificaciones` por Telegram
  (canales público, privado e interno según la certeza de la alerta). Demo en vivo:
  `python manage.py simular_alertas` (y `--limpiar` para borrarla). El push (FCM) está pendiente (#43).
- ✅ `ModeloRecurrencia` (I2): probabilidad de detecciones por celda de 0,1° para los 3 meses
  siguientes, con un gradient boosting por horizonte (AUC ≈ 0,89 en el último año, contra 0,86 de
  la recurrencia estacional). `python manage.py entrenar_modelo_recurrencia`; Celery Beat lo
  reentrena el día 2 de cada mes (~15 min en el servidor, ~1,2 GB). API: `/api/zonas-recurrentes/?mes=AAAA-MM`
  y `/api/zonas-recurrentes/meses/`.
- ✅ Históricos (I1c):
  - `cargar_incendios_ungrd`: 18.014 incendios forestales reportados a la UNGRD, 2019–2024.
  - `cargar_deforestacion_ideam`: deforestación anual del IDEAM por municipio, 2019–2025, a
    partir de los rasters oficiales del SMByC; los totales coinciden con la cifra oficial.
  - `validar_modelo_ungrd`: backtest del modelo contra los incendios reportados (AUC ≈ 0,69;
    el 82 % de los meses con reporte tuvo detección satelital).
- ✅ Producción en `https://vigia.foxyyts.qzz.io` (servidor propio con Docker Compose y túnel de
  Cloudflare, respaldo diario de la base). Ver [`DESPLIEGUE.md`](DESPLIEGUE.md).
- 🟡 App Android `com.vigia.foxyyts` en prueba cerrada de Play Store.
- ✅ Fotos de reportes (I5b): solo desde la cámara, con miniatura, comparación del EXIF con el
  reporte y purga según el estado (Ley 1581).
- ⬜ Notificaciones push (FCM, #43).

## Versiones y cambios

Ver [`CHANGELOG.md`](CHANGELOG.md) (Keep a Changelog + SemVer). Las versiones publicadas son
etiquetas `vX.Y.Z` sobre `main`. El CI (`.github/workflows/ci.yml`) corre pytest, ruff,
`makemigrations --check`, `flutter analyze` y `flutter test` en cada PR, y construye la imagen
de producción para correr `check --deploy`.

## API de datos abiertos

La documentación OpenAPI está en `/api/docs/` (Swagger UI) y el esquema en `/api/schema/`
(en producción: <https://vigia.foxyyts.qzz.io/api/docs/>). Los focos de calor, las zonas
recurrentes, los incendios reportados a la UNGRD y la capa histórica se consultan sin sesión,
con un límite de 20.000 consultas por hora por IP. Quien los reutilice debe citar la fuente
original: la tabla de fuentes y licencias está en la misma documentación.

## Datos de terceros

Las teselas del mapa son de OpenStreetMap (© OpenStreetMap contributors, ODbL). En producción
con tráfico real conviene usar un proveedor de teselas propio o de pago, por la
[política de uso de tile.openstreetmap.org](https://operations.osmfoundation.org/policies/tiles/).
Las licencias de los demás datos están en `backend/apps/*/data/LICENCIA.md` y en
`backend/apps/historico/LICENCIA.md`.

## Licencia

[GPL v3](LICENSE). Cualquiera puede usar y modificar este código; las versiones derivadas que
se distribuyan también deben ser open source bajo GPL — coherente con que Vigía está pensado
como herramienta de interés público para entidades gubernamentales colombianas.
