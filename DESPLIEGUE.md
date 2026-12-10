# Despliegue de Vigía

Producción corre en un servidor propio, accesible por SSH en una red privada, con Docker
Compose, en `~/Vigia`, sobre la rama `main`. El público entra por `https://vigia.foxyyts.qzz.io` gracias
al túnel de Cloudflare de Vigía (servicio `cloudflared`, perfil `publico`). La app Android
usa esa misma URL.

## Portátil y servidor: no correr el túnel en los dos

`cloudflared` solo arranca con `COMPOSE_PROFILES=publico`, que está puesto únicamente en el
`.env` del servidor. Si el portátil también lo corriera, Cloudflare repartiría el tráfico
entre las dos máquinas.

Por la misma razón, el `.env` del portátil lleva los `TELEGRAM_*` vacíos. Si no, el Celery de
desarrollo también mandaría alertas reales al canal.

## Desplegar una versión

Desde el portátil (release por PR `develop` → `main`). El portátil solo resuelve la rama o el tag; el servidor compila todo, la app web incluida:

```bash
export VIGIA_SERVIDOR=usuario@servidor
scripts/desplegar.sh          # main; o scripts/desplegar.sh <rama|tag>
```

El script:

1. Resuelve la rama o el tag a un commit.
2. Corre `respaldar_bd.sh` en el servidor (respaldo previo al despliegue).
3. Deja el servidor en ese commit exacto (`git checkout --detach`).
4. Corre `docker compose up -d --build --wait` y borra las imágenes viejas. La imagen de
   Nginx compila Flutter Web en una etapa previa (#34; la primera vez tarda unos minutos
   en bajar el SDK). Las migraciones se aplican al arrancar el backend y `--wait` espera
   los healthchecks.
5. Comprueba que la API y la web respondan 200 y que ningún contenedor quede `restarting`
   o `unhealthy`.

## `.env` del servidor (`~/Vigia/.env`, permisos 600)

Parte de `.env.example`. Diferencias con el portátil:

| Variable | Servidor |
|---|---|
| `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `DATABASE_URL` | Propias del servidor, distintas a las del portátil |
| `COMPOSE_PROFILES` | `publico` (arranca `cloudflared`) |
| `NGINX_PUERTO` | Un puerto libre del servidor, siempre en `127.0.0.1` |
| `TELEGRAM_*`, `NASA_FIRMS_MAP_KEY`, `UNGRD_SOCRATA_APP_TOKEN`, `CLOUDFLARE_TUNNEL_TOKEN` | Los reales |

## Respaldos

`scripts/respaldar_bd.sh` corre a diario por cron (02:30) y antes de cada despliegue. Hace un
`pg_dump -Fc` en `~/backups/vigia` y conserva 14 días. Para el cron:

```
30 2 * * * $HOME/Vigia/scripts/respaldar_bd.sh >> $HOME/respaldo.log 2>&1
```

Los respaldos están en el mismo disco del servidor: para sobrevivir a una falla del disco
conviene copiarlos a otro equipo (pendiente). Para comprobar que un respaldo sirve:
`docker compose exec -T db pg_restore --list < ruta/al/respaldo.dump | head`.

Restaurar un respaldo:

```bash
cd ~/Vigia
docker compose stop backend celery-worker celery-beat
docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' < ruta/al/vigia-AAAA-MM-DD-HHMM.dump
docker compose up -d
```

Las fotos de los reportes están en el volumen `vigia_media_files`. No entran en el
`pg_dump`; si importan, hay que respaldar también ese volumen.

## Volver a la versión anterior

```bash
git checkout v0.X.Y
scripts/desplegar.sh v0.X.Y
```

Así vuelven juntos el código del servidor y la app web (que no está en git: se compila en el
portátil). Si la versión nueva traía migraciones, antes hay que restaurar el respaldo que el
script tomó al desplegarla (el más reciente de `~/backups/vigia` antes de esa hora).

## App Android (AAB para Play Store)

Desde `app/`, con `app/android/key.properties` apuntando a la clave de subida:

```bash
V=0.X.Y+N   # la versión de pubspec.yaml
flutter build appbundle --release --obfuscate \
  --split-debug-info=$HOME/Proyectos/apps/Vigia/playstore/simbolos/$V
cp build/app/outputs/bundle/release/app-release.aab ~/Proyectos/apps/Vigia/playstore/app-release-$V.aab
```

`--obfuscate` deja `libapp.so` un 17 % más liviano. Los símbolos quedan fuera del repo y
son los que permiten leer las trazas de error de esa versión con `flutter symbolize`; hay
que guardarlos junto al AAB. R8 ya viene activo en release y los tiles del mapa ya se
cachean en disco (flutter_map 8).

**Forzar la actualización:** desde la 0.9.0 la app consulta `GET /api/app/version/` al
abrir. Si su versión es menor que `APP_VERSION_MINIMA` del `.env`, muestra «Actualiza
Vigía» con el enlace a Play. Subirla solo cuando la versión nueva ya esté publicada en
producción, y aplicarla con `docker compose up -d backend`. Las versiones anteriores a la
0.9.0 no hacen la consulta.

Para medir el mapa en un celular conectado por USB (resumen en
`app/build/mapa_31d_*.timeline_summary.json`):

```bash
flutter drive --profile --no-dds -d <id> \
  --dart-define=API_BASE_URL=https://vigia.foxyyts.qzz.io/api/ \
  --driver=test_driver/rendimiento_driver.dart \
  --target=integration_test/rendimiento_mapa_test.dart
```

Con `--dart-define=MAPA_RASTER=true` el mapa oscuro usa OpenStreetMap raster en vez del vectorial, para comparar. El modo (claro u oscuro) es el del sistema del celular: `adb shell cmd uimode night yes|no`.

## Pendientes de configuración (panel de Cloudflare)

- ✅ **Access** sobre `vigia.foxyyts.qzz.io/admin/` (configurado el 2-nov-2026).
