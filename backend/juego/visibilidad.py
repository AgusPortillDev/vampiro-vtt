"""Qué ve cada miembro. Todo lo que sale hacia el navegador pasa por aquí."""
from django.db.models import Q

from .models import Auditoria, Evento, Ficha, Miembro
from .reglas.catalogo import catalogo_publico
from .reglas.hoja import calcular
from .reglas.homebrew import catalogo_partida


def catalogo(partida):
    return catalogo_partida(partida.homebrew.values_list("tipo", "clave", "datos"))


def es_gm(miembro):
    return miembro.rol == Miembro.GM


def ver_partida(partida, miembro):
    return {"id": str(partida.id), "nombre": partida.nombre, "abierta": partida.abierta, "principios": partida.principios,
            "codigo": partida.codigo if es_gm(miembro) else None,
            "miembros": [{"id": m.usuario_id, "nombre": m.usuario.username, "rol": m.rol}
                         for m in partida.miembros.select_related("usuario").order_by("id")]}


def ver_personaje(p, miembro, cat):
    """Hoja completa para el GM y su dueño; nombre y color para los demás jugadores."""
    publico = {"id": p.id, "nombre": p.nombre, "color": p.color, "dueno": p.dueno_id}
    if es_gm(miembro) or p.dueno_id == miembro.usuario_id:
        return {**publico, "completo": True, "datos": p.datos, "calculado": calcular(p.datos, cat),
                "mazo": {"mano": p.mazo.mano, "activas": p.mazo.activas, "reserva": p.mazo.reserva}}
    return {**publico, "completo": False} if p.dueno_id else None


def ver_ficha(f, miembro):
    if f.oculta and not es_gm(miembro):
        return None
    dueno = f.personaje.dueno_id if f.personaje else None
    return {"id": f.id, "nombre": f.nombre, "color": f.color, "x": f.x, "y": f.y, "tamano": f.tamano, "oculta": f.oculta,
            "personaje": f.personaje_id if es_gm(miembro) or dueno else None,
            "movible": es_gm(miembro) or dueno == miembro.usuario_id}


def ver_mapa(m):
    return {"id": m.id, "nombre": m.nombre, "ancho": m.ancho, "alto": m.alto, "casilla": m.casilla,
            "cuadricula": m.cuadricula, "imagen": f"/api/mapas/{m.id}/imagen" if m.tipo_imagen else None}


def ver_tablero(partida, miembro):
    activo = partida.mapa_activo_id
    mapas = [ver_mapa(m) for m in partida.mapas.defer("imagen") if es_gm(miembro) or m.id == activo]
    fichas = Ficha.objects.filter(mapa_id=activo).select_related("personaje") if activo else []
    return {"activo": activo, "mapas": mapas, "fichas": [v for f in fichas if (v := ver_ficha(f, miembro))]}


def eventos_visibles(partida, miembro):
    q = Evento.objects.filter(partida=partida).select_related("autor")
    return q if es_gm(miembro) else q.filter(Q(secreto=False) | Q(autor=miembro.usuario_id))


def ver_evento(e, miembro):
    if e.secreto and not es_gm(miembro) and e.autor_id != miembro.usuario_id:
        return None
    return {"id": e.id, "tipo": e.tipo, "autor": e.autor_id, "autor_nombre": e.autor.username if e.autor else "—",
            "personaje": e.personaje_id, "secreto": e.secreto, "datos": e.datos, "creado": e.creado.isoformat()}


def auditoria_visible(partida, miembro):
    """El GM lo ve todo; un jugador, lo que hizo él y lo que le hicieron a sus personajes."""
    q = Auditoria.objects.filter(partida=partida)
    return q if es_gm(miembro) else q.filter(Q(autor=miembro.usuario_id) | Q(dueno_ref=miembro.usuario_id))


def ver_auditoria(a):
    return {"id": a.id, "autor": a.autor_nombre, "accion": a.accion, "objeto": a.objeto, "personaje": a.personaje_id_ref,
            "cambios": a.cambios, "creado": a.creado.isoformat()}


def estado(partida, miembro):
    cat = catalogo(partida)
    personajes = partida.personajes.select_related("mazo")
    return {
        "yo": {"id": miembro.usuario_id, "rol": miembro.rol}, "partida": ver_partida(partida, miembro),
        "catalogo": catalogo_publico(cat),
        "personajes": [v for p in personajes if (v := ver_personaje(p, miembro, cat))],
        "tablero": ver_tablero(partida, miembro),
        "eventos": [ver_evento(e, miembro) for e in reversed(eventos_visibles(partida, miembro).order_by("-id")[:80])],
    }
