"""Duración de la sesión según el cliente (#31).

- Web (`cli=web`, la app web manda `X-Vigia-Cliente: web` al iniciar sesión):
  hasta la medianoche siguiente, hora de Colombia. Rotar no la alarga: la
  medianoche que sigue a cualquier renovación es la misma.
- Resto (la app Android, también las versiones anteriores a la 0.9.0, que no
  mandan la cabecera): `REFRESH_TOKEN_LIFETIME` (30 días). Como cada
  renovación rota el refresh, el plazo cuenta desde el último uso.
"""

from datetime import datetime, time, timedelta

from django.utils import timezone
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

CLIENTE_WEB = "web"


def medianoche_siguiente(momento):
    local = timezone.localtime(momento)
    return datetime.combine(local.date() + timedelta(days=1), time.min, tzinfo=local.tzinfo)


class RefreshVigia(RefreshToken):
    def set_exp(self, claim="exp", from_time=None, lifetime=None):
        if claim == "exp" and self.payload.get("cli") == CLIENTE_WEB:
            from_time = from_time or self.current_time
            lifetime = medianoche_siguiente(from_time) - from_time
        super().set_exp(claim, from_time, lifetime)


class RefrescoVigiaSerializer(TokenRefreshSerializer):
    token_class = RefreshVigia
