from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
from rest_framework_simplejwt.utils import datetime_from_epoch

from apps.usuarios.models import EntidadPublica, Municipio, Usuario
from apps.usuarios.tokens import CLIENTE_WEB, RefreshVigia


# Versión de la política de tratamiento de datos publicada en /privacidad.html.
# Cambiarla cuando cambie el texto, para saber qué aceptó cada usuario.
POLITICA_VERSION = "2026-11-02"


class MunicipioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Municipio
        fields = ["id", "nombre", "departamento", "codigo_dane"]


class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = ["id", "username", "email", "rol", "municipio_residencia", "entidad"]
        read_only_fields = fields


class EntidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = EntidadPublica
        fields = ["id", "nombre"]


class GestionUsuarioSerializer(serializers.ModelSerializer):
    """"Gestionar Permisos": el staff cambia rol, entidad y si la cuenta está
    activa. El resto del perfil es del propio usuario."""

    entidad_nombre = serializers.CharField(source="entidad.nombre", read_only=True, default=None)

    class Meta:
        model = Usuario
        fields = ["id", "username", "email", "rol", "entidad", "entidad_nombre", "is_active", "date_joined",
                  "last_login"]
        read_only_fields = ["id", "username", "email", "date_joined", "last_login"]

    def validate(self, datos):
        rol = datos.get("rol", self.instance.rol)
        # La entidad solo aplica al administrador (limita su jurisdicción).
        if rol != Usuario.Rol.ADMINISTRADOR:
            datos["entidad"] = None
        return datos


class RecuperarSolicitudSerializer(serializers.Serializer):
    email = serializers.EmailField()


class RecuperarConfirmacionSerializer(serializers.Serializer):
    email = serializers.EmailField()
    codigo = serializers.RegexField(r"^\d{6}$", error_messages={"invalid": "El código tiene 6 dígitos."})
    password = serializers.CharField(write_only=True, style={"input_type": "password"})


class RegistroSerializer(serializers.ModelSerializer):
    """Registro público: SIEMPRE crea un ciudadano. Administradores y staff
    los crea el equipo desde el Django Admin, nunca por autoservicio."""

    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    email = serializers.EmailField(required=True)
    acepto_politica = serializers.BooleanField(
        write_only=True, help_text=f"Aceptación de la política de tratamiento de datos (versión {POLITICA_VERSION})."
    )

    class Meta:
        model = Usuario
        fields = ["id", "username", "email", "password", "municipio_residencia", "acepto_politica"]

    def validate_acepto_politica(self, valor):
        # Ley 1581: la autorización debe ser expresa; no hay casilla marcada por defecto.
        if valor is not True:
            raise serializers.ValidationError("Debes aceptar la política de tratamiento de datos.")
        return valor

    def validate_email(self, valor):
        if Usuario.objects.filter(email__iexact=valor).exists():
            raise serializers.ValidationError("Ya existe una cuenta con este correo.")
        return valor

    def validate(self, datos):
        # Se valida con el usuario candidato para que la política de
        # contraseñas pueda rechazar las parecidas al nombre/correo.
        validate_password(datos["password"], Usuario(username=datos["username"], email=datos["email"]))
        return datos

    def create(self, datos):
        datos.pop("acepto_politica")
        return Usuario.objects.create_user(
            rol=Usuario.Rol.CIUDADANO, politica_version=POLITICA_VERSION, politica_aceptada_en=timezone.now(), **datos
        )


class TokenVigiaSerializer(TokenObtainPairSerializer):
    """Agrega el rol al JWT para que la app decida qué pantallas mostrar sin
    una llamada extra (la autorización real siempre se valida en el backend).
    La app web se identifica con `X-Vigia-Cliente: web` y su sesión vence a
    la medianoche; la de Android dura 30 días sin uso (tokens.py)."""

    token_class = RefreshVigia

    @classmethod
    def get_token(cls, usuario):
        token = super().get_token(usuario)
        token["rol"] = usuario.rol
        token["username"] = usuario.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        if self.context["request"].headers.get("X-Vigia-Cliente") == CLIENTE_WEB:
            refresh = RefreshVigia(data["refresh"])
            refresh["cli"] = CLIENTE_WEB
            refresh.set_exp()
            # El token sale de nuevo con otro vencimiento: el registro de
            # tokens emitidos (para revocarlos) tiene que guardar este.
            OutstandingToken.objects.filter(jti=refresh["jti"]).update(
                token=str(refresh), expires_at=datetime_from_epoch(refresh["exp"])
            )
            data["refresh"] = str(refresh)
        return data
