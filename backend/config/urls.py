from django.urls import path, re_path

from juego import vistas as v

urlpatterns = [
    path("api/salud", v.salud),
    path("api/yo", v.yo),
    path("api/registro", v.registro),
    path("api/entrar", v.entrar),
    path("api/salir", v.salir),
    path("api/partidas", v.partidas),
    path("api/partidas/unirse", v.unirse),
    path("api/partidas/<uuid:pid>/mapas", v.subir_mapa),
    path("api/partidas/<uuid:pid>/auditoria", v.auditoria),
    path("api/mapas/<int:mid>/imagen", v.imagen_mapa),
    re_path(r"^(?!api/|static/|ws/|assets/).*$", v.aplicacion),
]
