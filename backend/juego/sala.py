"""WebSocket de una partida: recibe acciones y reparte a cada miembro lo que puede ver."""
import logging
import time

import redis.asyncio as redis
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.conf import settings

from . import visibilidad as V
from .acciones import ErrorAccion, ejecutar
from .models import Evento, Ficha, Miembro

log = logging.getLogger(__name__)
CADUCA = 60  # segundos sin latido para dar a alguien por desconectado


class Presencia:
    """Quién está en la sala, en Redis: {usuario:canal → último latido}."""

    def __init__(self, partida_id, usuario_id, canal):
        self.r = redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.clave, self.yo = f"vtt:presencia:{partida_id}", f"{usuario_id}:{canal}"

    async def latir(self):
        await self.r.zadd(self.clave, {self.yo: time.time()})
        await self.r.expire(self.clave, CADUCA * 2)

    async def salir(self):
        await self.r.zrem(self.clave, self.yo)

    async def presentes(self):
        await self.r.zremrangebyscore(self.clave, 0, time.time() - CADUCA)
        return sorted({int(x.split(":")[0]) for x in await self.r.zrange(self.clave, 0, -1)})

    async def cerrar(self):
        await self.r.aclose()


class SalaConsumer(AsyncJsonWebsocketConsumer):
    presencia = None

    async def connect(self):
        self.usuario = self.scope["user"]
        self.partida_id = str(self.scope["url_route"]["kwargs"]["pid"])
        self.grupo = f"partida.{self.partida_id}"
        await self.accept()
        if not self.usuario.is_authenticated or not await self._miembro():
            return await self.close(code=4403)
        await self.channel_layer.group_add(self.grupo, self.channel_name)
        self.presencia = Presencia(self.partida_id, self.usuario.id, self.channel_name)
        await self.presencia.latir()
        await self.send_json({"tipo": "estado", **await self._estado()})
        await self._anunciar()

    async def disconnect(self, code):
        if self.presencia:
            await self.channel_layer.group_discard(self.grupo, self.channel_name)
            await self.presencia.salir()
            await self._anunciar()
            await self.presencia.cerrar()

    async def _anunciar(self):
        await self.channel_layer.group_send(self.grupo, {"type": "sala.presentes", "ids": await self.presencia.presentes()})

    async def receive_json(self, msg, **_):
        if not isinstance(msg, dict) or not self.presencia:
            return
        tipo, datos, ref = msg.get("accion"), msg.get("datos") or {}, msg.get("ref")
        if tipo == "latido":
            await self.presencia.latir()
            return await self.send_json({"tipo": "presentes", "ids": await self.presencia.presentes()})
        if tipo == "ficha.arrastrar":
            return await self._arrastrar(datos)
        try:
            resultado, avisos = await database_sync_to_async(ejecutar)(self.usuario, self.partida_id, tipo, datos)
        except ErrorAccion as e:
            return await self.send_json({"tipo": "error", "ref": ref, "texto": str(e)})
        except Exception:
            log.exception("Fallo en la acción %s", tipo)
            return await self.send_json({"tipo": "error", "ref": ref, "texto": "Algo falló en el servidor. El cambio no se guardó."})
        if avisos:
            await self.channel_layer.group_send(self.grupo, {"type": "sala.cambios", "avisos": avisos})
        await self.send_json({"tipo": "ok", "ref": ref, "datos": resultado})

    async def _arrastrar(self, datos):
        """Movimiento en vivo, sin guardar. La posición final llega por `ficha.mover`."""
        x, y = datos.get("x"), datos.get("y")
        if not all(isinstance(n, (int, float)) and not isinstance(n, bool) and abs(n) < 1e6 for n in (x, y)):
            return
        ficha = await self._movible(datos.get("ficha"))
        if ficha:
            await self.channel_layer.group_send(self.grupo, {
                "type": "sala.arrastre", "canal": self.channel_name, "id": ficha.id, "x": x, "y": y, "oculta": ficha.oculta})

    # Mensajes del grupo
    async def sala_presentes(self, ev):
        await self.send_json({"tipo": "presentes", "ids": ev["ids"]})

    async def sala_arrastre(self, ev):
        if ev["canal"] != self.channel_name and (not ev["oculta"] or await self._soy_gm()):
            await self.send_json({"tipo": "arrastre", "id": ev["id"], "x": ev["x"], "y": ev["y"]})

    async def sala_cambios(self, ev):
        avisos = [tuple(a) for a in ev["avisos"]]
        if ("expulsado", self.usuario.id) in avisos or not await self._miembro():
            await self.send_json({"tipo": "expulsado"})
            return await self.close(code=4403)
        await self.send_json({"tipo": "cambios", "cambios": await self._vistas(avisos)})

    # Consultas
    @database_sync_to_async
    def _miembro(self):
        return self._cargar()

    def _cargar(self):
        return Miembro.objects.select_related("partida__mapa_activo", "usuario").defer("partida__mapa_activo__imagen") \
            .filter(partida_id=self.partida_id, usuario=self.usuario).first()

    @database_sync_to_async
    def _soy_gm(self):
        return Miembro.objects.filter(partida_id=self.partida_id, usuario=self.usuario, rol=Miembro.GM).exists()

    @database_sync_to_async
    def _estado(self):
        m = self._cargar()
        return V.estado(m.partida, m)

    @database_sync_to_async
    def _movible(self, fid):
        if not isinstance(fid, int):
            return None
        m = self._cargar()
        f = Ficha.objects.select_related("personaje").filter(id=fid, mapa_id=m.partida.mapa_activo_id).first() if m else None
        if not f or not (V.es_gm(m) or m.partida.abierta):
            return None
        vista = V.ver_ficha(f, m)
        return f if vista and vista["movible"] else None

    @database_sync_to_async
    def _vistas(self, avisos):
        m = self._cargar()
        if not m:
            return []
        partida, cat, salida = m.partida, None, []
        for clase, oid in avisos:
            if clase in ("personaje", "catalogo") and cat is None:
                cat = V.catalogo(partida)
            if clase == "partida":
                salida.append({"clase": clase, "datos": V.ver_partida(partida, m)})
            elif clase == "tablero":
                salida.append({"clase": clase, "datos": V.ver_tablero(partida, m)})
            elif clase == "catalogo":
                salida.append({"clase": clase, "datos": V.catalogo_publico(cat)})
                salida += [{"clase": "personaje", "id": p.id, "datos": V.ver_personaje(p, m, cat)}
                           for p in partida.personajes.select_related("mazo")]
            elif clase == "personaje":
                p = partida.personajes.select_related("mazo").filter(id=oid).first()
                salida.append({"clase": clase, "id": oid, "datos": V.ver_personaje(p, m, cat) if p else None})
            elif clase == "ficha":
                f = Ficha.objects.select_related("personaje").filter(id=oid, mapa_id=partida.mapa_activo_id).first()
                salida.append({"clase": clase, "id": oid, "datos": V.ver_ficha(f, m) if f else None})
            elif clase == "evento":
                e = Evento.objects.select_related("autor").filter(id=oid).first()
                if e and (v := V.ver_evento(e, m)):
                    salida.append({"clase": clase, "id": oid, "datos": v})
            elif clase == "auditoria":
                a = V.auditoria_visible(partida, m).filter(id=oid).first()
                if a:
                    salida.append({"clase": clase, "id": oid, "datos": V.ver_auditoria(a)})
        return salida
