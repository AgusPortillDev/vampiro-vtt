import io
from unittest import mock

from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, TransactionTestCase
from PIL import Image

from config.asgi import application
from juego import visibilidad as V
from juego.acciones import ErrorAccion, ejecutar
from juego.models import Auditoria, Evento, Ficha, Mapa, Miembro, Partida, Personaje


def montar(t):
    U = get_user_model()
    t.gm, t.ana, t.leo = (U.objects.create_user(n, password="colmillos-1") for n in ("gm", "ana", "leo"))
    t.partida = Partida.objects.create(nombre="Noches")
    t.partida.mapa_activo = Mapa.objects.create(partida=t.partida, nombre="Tablero")
    t.partida.save()
    Miembro.objects.create(partida=t.partida, usuario=t.gm, rol="gm")
    for u in (t.ana, t.leo):
        Miembro.objects.create(partida=t.partida, usuario=u)


class Mesa(TestCase):
    def setUp(self):
        montar(self)

    def hacer(self, quien, accion, **datos):
        return ejecutar(quien, self.partida.id, accion, datos)[0]

    def falla(self, quien, accion, texto="", /, **datos):
        with self.assertRaisesRegex(ErrorAccion, texto):
            self.hacer(quien, accion, **datos)

    def pj(self, quien, nombre="Vera", **campos):
        pid = self.hacer(quien, "personaje.crear", nombre=nombre)["id"]
        for k, v in campos.items():
            self.hacer(quien, "personaje.editar", personaje=pid, campo=k, valor=v)
        return pid

    def leer(self, pid):
        return Personaje.objects.select_related("mazo").get(id=pid)

    def ventrue(self, quien, **mas):
        return self.pj(quien, clan="ventrue", elecciones={"principal": "dominacion", "secundaria": "presencia"},
                       poderes=["compeler", "mesmerismo", "atemorizar"], **mas)

    def dados(self, *v):
        return mock.patch("juego.reglas.motor.d10", side_effect=list(v))

    # Permisos
    def test_cada_jugador_solo_toca_lo_suyo_y_el_gm_todo(self):
        pid = self.pj(self.ana)
        for accion, extra in (("personaje.editar", {"campo": "ansia", "valor": 5}), ("personaje.borrar", {}),
                              ("carta.usar", {"carta": "compeler"}), ("sangre.alzarse", {}), ("tirar", {"rasgos": ["fuerza"]}),
                              ("personaje.dano", {"registro": "salud", "tipo": "sup", "cantidad": 1}), ("ficha.crear", {"x": 1, "y": 1})):
            self.falla(self.leo, accion, "no es tuyo", personaje=pid, **extra)
        self.hacer(self.gm, "personaje.editar", personaje=pid, campo="ansia", valor=3)
        self.assertEqual(self.leer(pid).datos["ansia"], 3)

    def test_acciones_reservadas_al_narrador(self):
        for accion in ("sesion.cerrar", "homebrew.guardar", "mapa.crear", "escena.terminar", "miembro.expulsar",
                       "personaje.asignar", "ficha.editar", "frenesi.provocar", "partida.editar"):
            self.falla(self.ana, accion, "Solo el Narrador")
        ajeno = get_user_model().objects.create_user("ajeno")
        self.falla(ajeno, "chat", "Ya no formas parte", texto="hola")

    def test_fichas(self):
        pid = self.pj(self.ana)
        self.hacer(self.ana, "ficha.crear", personaje=pid, x=10, y=10)
        self.hacer(self.gm, "ficha.crear", nombre="Sicario", x=5, y=5, oculta=True)
        propia, oculta = Ficha.objects.all()
        self.hacer(self.ana, "ficha.mover", ficha=propia.id, x=99999, y=-4)
        propia.refresh_from_db()
        self.assertEqual((propia.x, propia.y), (1600, 0))
        self.falla(self.leo, "ficha.mover", ficha=propia.id, x=1, y=1)
        self.falla(self.ana, "ficha.mover", ficha=oculta.id, x=1, y=1)
        self.falla(self.ana, "ficha.crear", nombre="Trampa", x=1, y=1)
        ver = lambda u: len(V.ver_tablero(self.partida, self.partida.miembros.get(usuario=u))["fichas"])  # noqa: E731
        self.assertEqual((ver(self.gm), ver(self.ana)), (2, 1))

    def test_un_jugador_no_ve_hojas_ajenas_ni_tiradas_secretas(self):
        self.pj(self.ana, notas="mi secreto")
        self.pj(self.gm, "Príncipe")
        self.hacer(self.gm, "chat", texto="psst", secreto=True)
        cat = V.catalogo(self.partida)
        e = {u.username: V.estado(self.partida, self.partida.miembros.get(usuario=u)) for u in (self.gm, self.ana, self.leo)}
        self.assertNotIn("mi secreto", str(e["leo"]))
        self.assertIn("mi secreto", str(e["ana"]))
        self.assertEqual([len(e[n]["personajes"]) for n in ("gm", "ana", "leo")], [2, 1, 1])
        self.assertEqual([len(e[n]["eventos"]) for n in ("gm", "ana", "leo")], [1, 0, 0])
        self.assertEqual((e["gm"]["partida"]["codigo"], e["leo"]["partida"]["codigo"]), (self.partida.codigo, None))
        self.assertTrue(cat)

    def test_sesion_cerrada(self):
        pid = self.ventrue(self.ana, voluntad={"sup": 3, "agr": 0})
        self.hacer(self.gm, "sesion.cerrar")
        self.falla(self.ana, "carta.usar", "sesión está cerrada", personaje=pid, carta="compeler")
        self.hacer(self.ana, "personaje.editar", personaje=pid, campo="notas", valor="preparo la hoja")
        self.hacer(self.gm, "sesion.abrir")
        self.assertEqual(self.leer(pid).datos["voluntad"], {"sup": 1, "agr": 0}, "recupera su Compostura o Resolución")

    # Cartas y Ansia
    def test_usar_una_carta_calcula_el_ansia(self):
        pid = self.ventrue(self.ana)
        self.assertEqual(self.leer(pid).mazo.mano, ["compeler", "mesmerismo", "atemorizar"])
        # Rival 1 dado (falla), reserva 4 con 1 de Ansia (2 éxitos), control con un 3 (falla)
        with self.dados(2, 8, 7, 2, 4, 3):
            self.hacer(self.ana, "carta.usar", personaje=pid, carta="mesmerismo", reserva_rival=1)
        p = self.leer(pid)
        self.assertEqual((p.datos["ansia"], p.mazo.activas), (2, ["mesmerismo"]))
        d = Evento.objects.last().datos
        self.assertEqual((d["tirada"]["exitos"], d["control"]["antes"], d["control"]["ansia"]), (2, 1, 2))
        self.assertEqual(len(d["tirada"]["ansia"]), 1, "tira con el Ansia de antes del control")
        self.falla(self.ana, "carta.usar", "ya está en juego", personaje=pid, carta="mesmerismo")
        self.hacer(self.gm, "escena.terminar")
        self.assertIn("mesmerismo", self.leer(pid).mazo.mano)

    def test_carta_gratis_no_toca_el_ansia(self):
        pid = self.ventrue(self.ana)
        self.hacer(self.ana, "carta.usar", personaje=pid, carta="atemorizar")
        p = self.leer(pid)
        self.assertEqual((p.datos["ansia"], p.mazo.activas), (1, ["atemorizar"]))

    def test_ansia_cinco_impide_gastar_pero_no_usar_gratis(self):
        pid = self.ventrue(self.ana, ansia=5)
        self.falla(self.ana, "carta.usar", "Ansia 5", personaje=pid, carta="mesmerismo")
        self.hacer(self.ana, "carta.usar", personaje=pid, carta="compeler")

    def test_dos_controles_desde_ansia_cuatro_piden_frenesi(self):
        pid = self.pj(self.ana, clan="ventrue", ansia=4, elecciones={"principal": "presencia", "secundaria": "dominacion"})
        self.hacer(self.gm, "personaje.editar", personaje=pid, campo="disciplinas.presencia", valor=3)
        self.hacer(self.ana, "personaje.editar", personaje=pid, campo="poderes", valor=["majestad"])
        with self.dados(1, 1):
            self.hacer(self.ana, "carta.usar", personaje=pid, carta="majestad", sin_tirada=True)
        d = self.leer(pid).datos
        self.assertEqual((d["ansia"], d["frenesi"]), (5, {"tipo": "hambre", "dificultad": 4, "activo": False}))
        with self.dados(*[1] * 10):
            self.hacer(self.ana, "frenesi.resolver", personaje=pid)
        self.assertTrue(self.leer(pid).datos["frenesi"]["activo"])

    def test_carta_que_no_se_tiene(self):
        pid = self.ventrue(self.ana)
        self.falla(self.ana, "carta.usar", "no está en tu mano", personaje=pid, carta="majestad")
        self.hacer(self.ana, "carta.mover", personaje=pid, carta="compeler", zona="reserva")
        self.falla(self.ana, "carta.usar", "no está en tu mano", personaje=pid, carta="compeler")
        self.falla(self.ana, "carta.mover", personaje=pid, carta="compeler", zona="activas")

    def test_la_contienda_usa_la_hoja_del_objetivo_sin_revelarla(self):
        pid, npc = self.ventrue(self.ana), self.pj(self.gm, "Ghoul")
        self.hacer(self.gm, "personaje.editar", personaje=npc, campo="atributos.inteligencia", valor=5)
        self.hacer(self.gm, "ficha.crear", personaje=npc, x=1, y=1)
        # 5 + 2 del rival; 4 propios
        with self.dados(*[6] * 7, *[6] * 4):
            self.hacer(self.ana, "carta.usar", personaje=pid, carta="compeler", ficha=Ficha.objects.get().id)
        d = Evento.objects.last().datos
        self.assertEqual((d["tirada"]["dificultad"], d["tirada"]["victoria"], d["objetivo"]), (7, False, "Ghoul"))
        self.assertNotIn("inteligencia", str(d).lower())

    def test_repetir_con_voluntad_una_sola_vez(self):
        pid = self.pj(self.ana)
        with self.dados(1, 1, 1):
            self.hacer(self.ana, "tirar", personaje=pid, rasgos=["fuerza", "pelea"], modificador=1, dificultad=2)
        e = Evento.objects.last()
        self.falla(self.leo, "tirada.repetir", evento=e.id, dados=[0])
        with self.dados(8, 8):
            self.hacer(self.ana, "tirada.repetir", evento=e.id, dados=[0, 1])
        e.refresh_from_db()
        self.assertTrue(e.datos["tirada"]["victoria"])
        self.assertEqual(self.leer(pid).datos["voluntad"]["sup"], 1)
        self.falla(self.ana, "tirada.repetir", "Ya repetiste", evento=e.id, dados=[0])

    def test_alimentarse_cobra_defectos_y_prohibicion(self):
        pid = self.ventrue(self.ana, ansia=4)
        self.hacer(self.ana, "sangre.alimentar", personaje=pid, fuente="humano", fuera_preferencia=True, resonancia="colerica", intensa=True)
        d = self.leer(pid).datos
        self.assertEqual((d["ansia"], d["voluntad"]["sup"], d["resonancia"]), (2, 1, {"tipo": "colerica", "intensa": True}))
        otro = self.pj(self.leo, clan="brujah", depredador="granjero", ansia=4)
        self.hacer(self.leo, "sangre.alimentar", personaje=otro, fuente="humano")
        self.assertEqual(self.leer(otro).datos["voluntad"]["sup"], 2)

    def test_alzarse_con_ansia_cinco_es_letargo(self):
        pid = self.pj(self.ana, ansia=5)
        with self.dados(1):
            self.hacer(self.ana, "sangre.alzarse", personaje=pid)
        self.assertTrue(self.leer(pid).datos["letargo"])
        self.falla(self.ana, "sangre.don", "Letargo", personaje=pid, don="rubor")

    # Auditoría
    def test_auditoria_guarda_antes_y_despues_y_no_se_toca(self):
        pid = self.pj(self.ana)
        self.hacer(self.gm, "personaje.editar", personaje=pid, campo="atributos.fuerza", valor=4)
        a = Auditoria.objects.first()
        self.assertEqual((a.autor_nombre, a.cambios), ("gm", [{"campo": "atributos.fuerza", "antes": 2, "despues": 4}]))
        for intento in (a.save, a.delete, Auditoria.objects.all().delete, lambda: Auditoria.objects.update(autor_nombre="x")):
            with self.assertRaises(TypeError):
                intento()
        n = Auditoria.objects.count()
        self.hacer(self.gm, "personaje.editar", personaje=pid, campo="atributos.fuerza", valor=4)
        self.assertEqual(Auditoria.objects.count(), n, "un cambio que no cambia nada no se anota")
        self.assertEqual(V.auditoria_visible(self.partida, self.partida.miembros.get(usuario=self.leo)).count(), 0)
        self.assertIn(a, V.auditoria_visible(self.partida, self.partida.miembros.get(usuario=self.ana)))

    # Homebrew
    def test_homebrew_de_principio_a_fin(self):
        disc = self.hacer(self.gm, "homebrew.guardar", tipo="disciplina", contenido={"nombre": "Vicisitud"})["clave"]
        poder = self.hacer(self.gm, "homebrew.guardar", tipo="poder", contenido={
            "nombre": "Moldear Carne", "disciplina": disc, "nivel": 1, "coste": 1, "duracion": "escena"})["clave"]
        pid = self.pj(self.ana, clan="caitiff", elecciones={"principal": disc, "secundaria": "auspex"}, poderes=[poder])
        with self.dados(1, 1):  # Potencia 1 tira dos dados en Poderes de nivel 1
            self.hacer(self.ana, "carta.usar", personaje=pid, carta=poder)
        self.assertEqual(self.leer(pid).datos["ansia"], 2)
        self.falla(self.gm, "homebrew.borrar", "Todavía lo usa", clave=poder)
        # Subir el nivel del Poder lo bloquea y lo saca de las cartas
        self.hacer(self.gm, "homebrew.guardar", clave=poder, contenido={
            "nombre": "Moldear Carne", "disciplina": disc, "nivel": 5, "coste": 1, "duracion": "escena"})
        self.assertEqual(self.leer(pid).mazo.activas, [])
        self.hacer(self.ana, "personaje.borrar", personaje=pid)
        self.hacer(self.gm, "homebrew.borrar", clave=poder)
        self.hacer(self.gm, "homebrew.borrar", clave=disc)

    def test_expulsar_devuelve_los_personajes_al_narrador(self):
        pid = self.pj(self.ana)
        self.hacer(self.gm, "miembro.expulsar", usuario=self.ana.id)
        self.assertIsNone(self.leer(pid).dueno)
        self.falla(self.ana, "chat", "Ya no formas parte", texto="hola")


class Web(TestCase):
    def setUp(self):
        cache.clear()
        montar(self)

    def test_cuentas_y_unirse(self):
        c = Client()
        self.assertEqual(c.get("/api/partidas").status_code, 401)
        post = lambda url, **d: c.post(url, d, content_type="application/json")  # noqa: E731
        self.assertEqual(post("/api/registro", nombre="Eva", clave="123").status_code, 400)
        self.assertEqual(post("/api/registro", nombre="ANA", clave="colmillos-1").status_code, 400)
        self.assertEqual(post("/api/registro", nombre="Eva", clave="colmillos-1").status_code, 200)
        self.assertEqual(post("/api/partidas/unirse", codigo="NOEXISTE").status_code, 400)
        self.assertEqual(post("/api/partidas/unirse", codigo=self.partida.codigo.lower()).status_code, 200)
        self.assertEqual(c.get("/api/partidas").json()["partidas"][0]["rol"], "jugador")

    def test_mapas(self):
        gm, ana = Client(), Client()
        gm.force_login(self.gm)
        ana.force_login(self.ana)
        b = io.BytesIO()
        Image.new("RGB", (300, 200), "red").save(b, "PNG")
        url = f"/api/partidas/{self.partida.id}/mapas"
        img = lambda: SimpleUploadedFile("eliseo.png", b.getvalue())  # noqa: E731
        self.assertEqual(ana.post(url, {"imagen": img()}).status_code, 403)
        self.assertEqual(gm.post(url, {"imagen": SimpleUploadedFile("x.png", b"<svg onload=alert(1)>")}).status_code, 400)
        uno, dos = (gm.post(url, {"imagen": img()}).json()["id"] for _ in range(2))
        self.assertEqual(ana.get(f"/api/mapas/{dos}/imagen")["Content-Type"], "image/png")
        self.assertEqual(ana.get(f"/api/mapas/{uno}/imagen").status_code, 404, "solo ve el mapa activo")
        self.assertEqual(gm.get(f"/api/mapas/{uno}/imagen").status_code, 200)

    def test_limite_de_intentos(self):
        codigos = [Client().post("/api/entrar", {"nombre": "gm", "clave": "no"}, content_type="application/json").status_code
                   for _ in range(21)]
        self.assertEqual((codigos[0], codigos[-1]), (400, 429))


class Sala(TransactionTestCase):
    def setUp(self):
        self.colas = {}

    async def conectar(self, usuario):
        c = Client()
        await sync_to_async(c.force_login)(usuario)
        cookie = f"sessionid={c.cookies['sessionid'].value}".encode()
        ws = WebsocketCommunicator(application, f"/ws/partidas/{self.partida.id}",
                                   headers=[(b"cookie", cookie), (b"origin", b"http://localhost")])
        ok, _ = await ws.connect()
        self.assertTrue(ok)
        return ws

    async def hasta(self, ws, tipo):
        """Espera un mensaje de ese tipo y guarda los demás para después."""
        cola = self.colas.setdefault(id(ws), [])
        while True:
            for i, m in enumerate(cola):
                if m["tipo"] == tipo:
                    return cola.pop(i)
            cola.append(await ws.receive_json_from(timeout=5))

    async def test_tres_personas_en_la_misma_sala(self):
        await sync_to_async(montar)(self)
        gm, ana, leo = [await self.conectar(u) for u in (self.gm, self.ana, self.leo)]
        for ws in (gm, ana, leo):
            self.assertEqual((await self.hasta(ws, "estado"))["partida"]["nombre"], "Noches")
        await gm.send_json_to({"accion": "latido"})
        while len((await self.hasta(gm, "presentes"))["ids"]) < 3:
            pass
        await ana.send_json_to({"accion": "personaje.crear", "ref": 1, "datos": {"nombre": "Vera"}})
        vistas = [(await self.hasta(ws, "cambios"))["cambios"] for ws in (gm, ana, leo)]
        pj = [next(c["datos"] for c in v if c["clase"] == "personaje") for v in vistas]
        self.assertEqual([p["completo"] for p in pj], [True, True, False])
        self.assertEqual([any(c["clase"] == "auditoria" for c in v) for v in vistas], [True, True, False])
        ok = await self.hasta(ana, "ok")
        await leo.send_json_to({"accion": "personaje.borrar", "ref": 2, "datos": {"personaje": ok["datos"]["id"]}})
        self.assertIn("no es tuyo", (await self.hasta(leo, "error"))["texto"])
        await gm.send_json_to({"accion": "miembro.expulsar", "ref": 3, "datos": {"usuario": self.leo.id}})
        await self.hasta(leo, "expulsado")
        for ws in (gm, ana, leo):
            await ws.disconnect()

    async def test_un_desconocido_no_entra(self):
        await sync_to_async(montar)(self)
        ajeno = await sync_to_async(get_user_model().objects.create_user)("ajeno")
        ws = await self.conectar(ajeno)
        self.assertEqual((await ws.receive_output(timeout=5))["code"], 4403)
