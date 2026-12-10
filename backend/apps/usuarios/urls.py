from django.urls import path
from rest_framework.routers import SimpleRouter
from apps.usuarios.views import (
    CerrarSesionView,
    EntidadViewSet,
    GestionUsuarioViewSet,
    MunicipioViewSet,
    RecuperarConfirmacionView,
    RecuperarSolicitudView,
    RefrescoView,
    RegistroView,
    TokenView,
    YoView,
    version_app_view,
)

router = SimpleRouter()
router.register("municipios", MunicipioViewSet, basename="municipio")
router.register("usuarios", GestionUsuarioViewSet, basename="usuario")
router.register("entidades", EntidadViewSet, basename="entidad")

urlpatterns = [
    path("auth/registro/", RegistroView.as_view(), name="registro"),
    path("auth/token/", TokenView.as_view(), name="token"),
    path("auth/token/refresh/", RefrescoView.as_view(), name="token-refresh"),
    path("auth/logout/", CerrarSesionView.as_view(), name="logout"),
    path("auth/recuperar/", RecuperarSolicitudView.as_view(), name="recuperar"),
    path("auth/recuperar/confirmar/", RecuperarConfirmacionView.as_view(), name="recuperar-confirmar"),
    path("auth/yo/", YoView.as_view(), name="yo"),
    path("app/version/", version_app_view, name="version-app"),
] + router.urls
