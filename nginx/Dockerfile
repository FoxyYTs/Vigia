# Build context: la raíz del repo (ver docker-compose.yml y .dockerignore).
# Etapa 1: compila la app Flutter Web; así un clon limpio o un servidor sin
# Flutter puede servirla (Twelve-Factor V, #34). Misma versión que el CI.
FROM debian:bookworm-slim AS web

ARG FLUTTER_VERSION=3.47.2
ARG FLUTTER_SHA256=447878859d01ca9bfdb99a85f245af07ed8a15fedcd9d189c4749e8e92d1f185

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl git unzip xz-utils \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL -o /tmp/flutter.tar.xz \
       "https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/flutter_linux_${FLUTTER_VERSION}-stable.tar.xz" \
    && echo "${FLUTTER_SHA256}  /tmp/flutter.tar.xz" | sha256sum -c - \
    && tar -xJf /tmp/flutter.tar.xz -C /opt \
    && rm /tmp/flutter.tar.xz \
    && git config --global --add safe.directory /opt/flutter

ENV PATH=/opt/flutter/bin:$PATH
RUN flutter config --no-analytics --no-cli-animations >/dev/null && flutter precache --web

WORKDIR /src
# Las dependencias en su propia capa: solo se bajan de nuevo si cambia pubspec.
COPY app/pubspec.yaml app/pubspec.lock ./
RUN flutter pub get
COPY app/ ./
RUN flutter build web --release

# Etapa 2: Nginx con la app ya compilada.
FROM nginx:1.27-alpine

COPY nginx/nginx.conf /etc/nginx/conf.d/default.conf
COPY nginx/proxy_django.conf /etc/nginx/snippets/proxy_django.conf
COPY --from=web /src/build/web /usr/share/nginx/html
