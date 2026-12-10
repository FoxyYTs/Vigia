from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.usuarios.tokens import medianoche_siguiente

pytestmark = pytest.mark.django_db

BOGOTA = ZoneInfo("America/Bogota")
CREDENCIALES = {"username": "ciudadano1", "password": "clave-segura-1"}


def _dias_hasta_vencer(refresh):
    return (RefreshToken(refresh)["exp"] - timezone.now().timestamp()) / 86400


def test_medianoche_siguiente_es_en_hora_de_colombia():
    # 23:30 en Bogotá = 04:30 UTC del día siguiente.
    momento = datetime(2026, 12, 10, 4, 30, tzinfo=ZoneInfo("UTC"))
    assert medianoche_siguiente(momento) == datetime(2026, 12, 10, 0, 0, tzinfo=BOGOTA)


def test_la_web_vence_a_la_medianoche_aunque_renueve(api, ciudadano):
    tokens = api.post("/api/auth/token/", CREDENCIALES, HTTP_X_VIGIA_CLIENTE="web").data
    esperado = medianoche_siguiente(timezone.now()).timestamp()
    assert RefreshToken(tokens["refresh"])["exp"] == pytest.approx(esperado, abs=2)
    nuevo = api.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]}).data["refresh"]
    assert RefreshToken(nuevo)["exp"] == pytest.approx(esperado, abs=2)


def test_el_celular_tiene_30_dias_que_se_renuevan(api, ciudadano):
    # Sin cabecera, como la app 0.8.1 que ya está en Play.
    tokens = api.post("/api/auth/token/", CREDENCIALES).data
    assert _dias_hasta_vencer(tokens["refresh"]) == pytest.approx(30, abs=0.01)
    nuevo = api.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]}).data["refresh"]
    assert _dias_hasta_vencer(nuevo) == pytest.approx(30, abs=0.01)


def test_el_registro_de_tokens_guarda_el_vencimiento_de_la_web(api, ciudadano):
    tokens = api.post("/api/auth/token/", CREDENCIALES, HTTP_X_VIGIA_CLIENTE="web").data
    registro = OutstandingToken.objects.get(jti=RefreshToken(tokens["refresh"])["jti"])
    assert registro.expires_at.timestamp() == RefreshToken(tokens["refresh"])["exp"]


def test_el_logout_revoca_la_sesion_web(api, ciudadano):
    tokens = api.post("/api/auth/token/", CREDENCIALES, HTTP_X_VIGIA_CLIENTE="web").data
    assert api.post("/api/auth/logout/", {"refresh": tokens["refresh"]}).status_code == 200
    assert api.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]}).status_code == 401
