"""Cuentas, lista de partidas, mapas y auditoría. El juego en sí va por WebSocket (sala.py)."""
import io
import json
from functools import wraps

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import FileResponse, HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
from PIL import Image

from . import visibilidad as V
from .acciones import Contexto, activar
from .models import Mapa, Miembro, Partida

Usuario = get_user_model()
FORMATOS = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}


def error(texto, estado=400):
    return JsonResponse({"error": texto}, status=estado)


def cuerpo(req):
    try:
        d = json.loads(req.body or b"{}")
    except ValueError:
        d = None
    return d if isinstance(d, dict) else {}


def privado(vista):
    @wraps(vista)
    def f(req, *a, **k):
        return vista(req, *a, **k) if req.user.is_authenticated else error("Entra con tu cuenta.", 401)
    return f


def limitar(req, que, maximo, segundos):
    """True si esta IP ha superado los intentos permitidos."""
    # Tras un proxy, la última IP es la que añadió él: las anteriores las puede inventar el cliente
    ip = (req.headers.get("X-Forwarded-For", "").split(",")[-1].strip() if settings.HTTPS else "") or req.META.get("REMOTE_ADDR", "")
    clave = f"limite:{que}:{ip}"
    cache.add(clave, 0, segundos)
    try:
        return cache.incr(clave) > maximo
    except ValueError:
        return False


def salud(_req):
    return JsonResponse({"ok": True})


@ensure_csrf_cookie
@require_GET
def yo(req):
    u = req.user
    return JsonResponse({"usuario": {"id": u.id, "nombre": u.username} if u.is_authenticated else None})


@require_POST
def registro(req):
    if limitar(req, "registro", 20, 3600):
        return error("Demasiadas cuentas nuevas desde aquí. Prueba más tarde.", 429)
    d = cuerpo(req)
    nombre, clave = str(d.get("nombre") or "").strip(), str(d.get("clave") or "")
    if not 3 <= len(nombre) <= 30:
        return error("El nombre debe tener entre 3 y 30 caracteres.")
    try:
        validate_password(clave)
    except ValidationError as e:
        return error(" ".join(e.messages))
    if Usuario.objects.filter(username__iexact=nombre).exists():
        return error("Ese nombre ya está en uso.")
    try:
        with transaction.atomic():
            u = Usuario.objects.create_user(nombre, password=clave)
    except IntegrityError:
        return error("Ese nombre ya está en uso.")
    login(req, u)
    return JsonResponse({"usuario": {"id": u.id, "nombre": u.username}})


@require_POST
def entrar(req):
    d = cuerpo(req)
    if limitar(req, "entrar", 20, 600):
        return error("Demasiados intentos. Espera diez minutos.", 429)
    u = authenticate(req, username=str(d.get("nombre") or "").strip(), password=str(d.get("clave") or ""))
    if not u:
        return error("El nombre o la contraseña no coinciden.")
    login(req, u)
    return JsonResponse({"usuario": {"id": u.id, "nombre": u.username}})


@require_POST
def salir(req):
    logout(req)
    return JsonResponse({})


@privado
def partidas(req):
    if req.method == "POST":
        nombre = str(cuerpo(req).get("nombre") or "").strip()[:80]
        if not nombre:
            return error("Ponle un nombre a la partida.")
        if Miembro.objects.filter(usuario=req.user, rol=Miembro.GM).count() >= 30:
            return error("Has llegado al máximo de treinta partidas.")
        with transaction.atomic():
            p = Partida.objects.create(nombre=nombre)
            m = Miembro.objects.create(partida=p, usuario=req.user, rol=Miembro.GM)
            p.mapa_activo = Mapa.objects.create(partida=p, nombre="Tablero")
            p.save()
            Contexto(p, m, {}).auditar("Creó la partida", nombre)
        return JsonResponse({"id": str(p.id)})
    ms = Miembro.objects.filter(usuario=req.user).select_related("partida").order_by("-partida__creada")
    return JsonResponse({"partidas": [
        {"id": str(m.partida_id), "nombre": m.partida.nombre, "rol": m.rol, "abierta": m.partida.abierta,
         "miembros": m.partida.miembros.count()} for m in ms]})


@privado
@require_POST
def unirse(req):
    if limitar(req, "unirse", 30, 600):
        return error("Demasiados intentos. Espera diez minutos.", 429)
    codigo = str(cuerpo(req).get("codigo") or "").strip().upper()
    p = Partida.objects.filter(codigo=codigo).first()
    if not p:
        return error("Ese código no corresponde a ninguna partida.")
    m, nuevo = Miembro.objects.get_or_create(partida=p, usuario=req.user)
    if nuevo:
        c = Contexto(p, m, {})
        c.auditar("Se unió a la partida", p.nombre)
        c.avisar("partida")
        avisar_sala(p, c.avisos)
    return JsonResponse({"id": str(p.id)})


def avisar_sala(partida, avisos):
    async_to_sync(get_channel_layer().group_send)(f"partida.{partida.id}", {"type": "sala.cambios", "avisos": avisos})


def miembro_de(req, pid):
    return Miembro.objects.select_related("partida", "usuario").filter(partida_id=pid, usuario=req.user).first()


@privado
@require_POST
def subir_mapa(req, pid):
    m = miembro_de(req, pid)
    if not m or not V.es_gm(m):
        return error("Solo el Narrador puede subir mapas.", 403)
    archivo = req.FILES.get("imagen")
    if not archivo:
        return error("Elige una imagen.")
    if archivo.size > settings.MAPA_MAX_BYTES:
        return error("La imagen no puede pasar de 12 MB.")
    datos = archivo.read()
    try:
        with Image.open(io.BytesIO(datos)) as im:
            formato, (ancho, alto) = im.format, im.size
            im.verify()
    except Exception:
        formato = None
    if formato not in FORMATOS:
        return error("Usa una imagen PNG, JPG o WebP.")
    if ancho * alto > 60_000_000:
        return error("La imagen es demasiado grande: reduce sus dimensiones.")
    with transaction.atomic():
        partida = Partida.objects.select_for_update().get(id=pid)
        if partida.mapas.count() >= 40:
            return error("Has llegado al máximo de cuarenta mapas. Borra alguno.")
        mapa = Mapa.objects.create(partida=partida, nombre=(req.POST.get("nombre") or archivo.name).strip()[:80] or "Mapa",
                                   imagen=datos, tipo_imagen=FORMATOS[formato], ancho=ancho, alto=alto,
                                   casilla=max(20, min(300, round(ancho / 24))))
        c = Contexto(partida, m, {})
        c.auditar("Subió un mapa", mapa.nombre)
        activar(c, mapa)
    avisar_sala(partida, c.avisos)
    return JsonResponse({"id": mapa.id})


@privado
@require_GET
def imagen_mapa(req, mid):
    mapa = Mapa.objects.select_related("partida").filter(id=mid).first()
    m = miembro_de(req, mapa.partida_id) if mapa else None
    if not m or not mapa.tipo_imagen or not (V.es_gm(m) or mapa.partida.mapa_activo_id == mapa.id):
        return error("Ese mapa no existe.", 404)
    r = HttpResponse(bytes(mapa.imagen), content_type=mapa.tipo_imagen)
    r["Cache-Control"] = "private, max-age=86400"
    return r


@privado
@require_GET
def auditoria(req, pid):
    m = miembro_de(req, pid)
    if not m:
        return error("No formas parte de esa partida.", 404)
    q = V.auditoria_visible(m.partida, m)
    for campo, filtro in (("antes", "id__lt"), ("personaje", "personaje_id_ref")):
        if (v := req.GET.get(campo, "")).isdigit():
            q = q.filter(**{filtro: int(v)})
    filas = [V.ver_auditoria(a) for a in q[:51]]
    return JsonResponse({"entradas": filas[:50], "mas": len(filas) > 50})


def aplicacion(_req):
    """Cualquier otra ruta sirve la aplicación de React."""
    indice = settings.FRONTEND / "index.html"
    if not indice.is_file():
        return error("Falta compilar el frontend: npm run build.", 404)
    r = FileResponse(indice.open("rb"), content_type="text/html")
    r["Cache-Control"] = "no-cache"
    return r
