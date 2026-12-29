"""Todo lo que cambia una partida entra por `ejecutar`.

Cada acción comprueba permisos, valida, guarda, anota la auditoría y devuelve
qué objetos cambiaron. La sala avisa después a cada miembro con lo que puede ver.
Las acciones de una misma partida se ejecutan de una en una (bloqueo de fila).
"""
import re
from dataclasses import dataclass, field

from django.db import transaction

from . import visibilidad
from .models import Auditoria, Evento, Ficha, Homebrew, Mapa, Mazo, Miembro, Partida, Personaje
from .reglas import hoja as H
from .reglas import homebrew as HB
from .reglas import motor
from .reglas.catalogo import FUENTES


class ErrorAccion(Exception):
    """El mensaje se muestra tal cual a quien intentó la acción."""


@dataclass
class Contexto:
    partida: Partida
    miembro: Miembro
    datos: dict
    avisos: list = field(default_factory=list)
    _cat: dict | None = None

    @property
    def gm(self):
        return self.miembro.rol == Miembro.GM

    @property
    def usuario(self):
        return self.miembro.usuario

    @property
    def cat(self):
        if self._cat is None:
            self._cat = visibilidad.catalogo(self.partida)
        return self._cat

    def avisar(self, clase, id=None):
        if (clase, id) not in self.avisos:
            self.avisos.append((clase, id))

    def auditar(self, accion, objeto, cambios=(), personaje=None):
        a = Auditoria.objects.create(
            partida=self.partida, autor=self.usuario, autor_nombre=self.usuario.username, accion=accion, objeto=objeto[:120],
            cambios=[{"campo": c, "antes": x, "despues": y} for c, x, y in cambios],
            personaje_id_ref=personaje.id if personaje else None, dueno_ref=personaje.dueno_id if personaje else None)
        self.avisar("auditoria", a.id)

    def evento(self, tipo, datos, personaje=None, secreto=False):
        e = Evento.objects.create(partida=self.partida, autor=self.usuario, personaje=personaje, tipo=tipo,
                                  datos=datos, secreto=secreto)
        self.avisar("evento", e.id)
        return e

    # Lectura de los datos recibidos
    def texto(self, campo, maximo=80, obligatorio=True):
        v = self.datos.get(campo)
        v = v.strip()[:maximo] if isinstance(v, str) else ""
        if obligatorio and not v:
            raise ErrorAccion(f"Falta «{campo}».")
        return v

    def entero(self, campo, minimo, maximo, defecto=None):
        v = self.datos.get(campo, defecto)
        if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= maximo:
            raise ErrorAccion(f"«{campo}» debe estar entre {minimo} y {maximo}.")
        return v

    def color(self, defecto):
        v = self.datos.get("color", defecto)
        if not isinstance(v, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", v):
            raise ErrorAccion("Color no válido.")
        return v

    # Objetos con permiso comprobado
    def personaje(self, campo="personaje"):
        pid = self.datos.get(campo)
        p = self.partida.personajes.select_related("mazo").filter(id=pid).first() if isinstance(pid, int) else None
        if not p or not (self.gm or p.dueno_id == self.usuario.id):
            raise ErrorAccion("Ese personaje no es tuyo.")
        return p

    def ficha(self, solo_visible=False):
        fid = self.datos.get("ficha")
        f = Ficha.objects.select_related("personaje", "mapa").filter(id=fid, mapa__partida=self.partida).first() \
            if isinstance(fid, int) else None
        propia = f and f.personaje and f.personaje.dueno_id == self.usuario.id
        if not f or not (self.gm or (not f.oculta and (solo_visible or propia))):
            raise ErrorAccion("Esa ficha no es tuya.")
        return f


ACCIONES = {}


def accion(nombre, gm=False, mesa=False):
    """gm: solo el Narrador. mesa: exige la sesión abierta (el GM puede siempre)."""
    def registrar(f):
        ACCIONES[nombre] = (f, gm, mesa)
        return f
    return registrar


def ejecutar(usuario, partida_id, nombre, datos):
    if nombre not in ACCIONES or not isinstance(datos, dict):
        raise ErrorAccion("Acción desconocida.")
    f, solo_gm, mesa = ACCIONES[nombre]
    with transaction.atomic():
        partida = Partida.objects.select_for_update().filter(id=partida_id).first()
        miembro = Miembro.objects.select_related("usuario").filter(partida=partida, usuario=usuario).first() if partida else None
        if not miembro:
            raise ErrorAccion("Ya no formas parte de esta partida.")
        if solo_gm and miembro.rol != Miembro.GM:
            raise ErrorAccion("Solo el Narrador puede hacer eso.")
        if mesa and not partida.abierta and miembro.rol != Miembro.GM:
            raise ErrorAccion("La sesión está cerrada. Espera a que el Narrador la abra.")
        ctx = Contexto(partida, miembro, datos)
        try:
            resultado = f(ctx)
        except ValueError as e:  # incluye ErrorHoja
            raise ErrorAccion(str(e)) from e
        return resultado or {}, ctx.avisos


# ── Partida ──────────────────────────────────────────────────────

@accion("partida.editar", gm=True)
def partida_editar(c):
    cambios = []
    for campo, maximo in (("nombre", 80), ("principios", 2000)):
        if campo in c.datos:
            antes, nuevo = getattr(c.partida, campo), c.texto(campo, maximo, campo == "nombre")
            if antes != nuevo:
                setattr(c.partida, campo, nuevo)
                cambios.append((campo, antes, nuevo))
    if cambios:
        c.partida.save()
        c.auditar("Editó la partida", c.partida.nombre, cambios)
        c.avisar("partida")


@accion("sesion.abrir", gm=True)
def sesion_abrir(c):
    if c.partida.abierta:
        raise ErrorAccion("La sesión ya está abierta.")
    c.partida.abierta = True
    c.partida.save()
    c.auditar("Abrió la sesión", c.partida.nombre)
    # Al empezar la sesión se recupera Voluntad superficial (pág. 127)
    for p in c.partida.personajes.select_related("mazo"):
        cura = min(p.datos["voluntad"]["sup"], max(p.datos["atributos"]["compostura"], p.datos["atributos"]["resolucion"]))
        if cura:
            guardar(c, p, "Recuperó Fuerza de Voluntad", {"voluntad": {**p.datos["voluntad"], "sup": p.datos["voluntad"]["sup"] - cura}})
    c.evento("sistema", {"texto": "El Narrador abre la sesión."})
    c.avisar("partida")


@accion("sesion.cerrar", gm=True)
def sesion_cerrar(c):
    if not c.partida.abierta:
        raise ErrorAccion("La sesión ya está cerrada.")
    c.partida.abierta = False
    c.partida.save()
    c.auditar("Cerró la sesión", c.partida.nombre)
    c.evento("sistema", {"texto": "El Narrador cierra la sesión."})
    c.avisar("partida")


@accion("escena.terminar", gm=True)
def escena_terminar(c):
    for p in c.partida.personajes.select_related("mazo"):
        retirar_activas(c, p, {"escena"})
        if p.datos["frenesi"]:
            guardar(c, p, "Terminó la escena", {"frenesi": None})
    c.auditar("Terminó la escena", c.partida.nombre)
    c.evento("sistema", {"texto": "Termina la escena."})


@accion("miembro.expulsar", gm=True)
def miembro_expulsar(c):
    m = c.partida.miembros.select_related("usuario").filter(usuario_id=c.datos.get("usuario"), rol=Miembro.JUGADOR).first()
    if not m:
        raise ErrorAccion("Ese jugador no está en la partida.")
    for p in c.partida.personajes.filter(dueno=m.usuario):
        p.dueno = None
        p.save()
        c.avisar("personaje", p.id)
    c.auditar("Expulsó a un jugador", m.usuario.username)
    c.avisar("expulsado", m.usuario_id)
    c.avisar("tablero")
    c.avisar("partida")
    m.delete()


# ── Personajes ───────────────────────────────────────────────────

def cartas_disponibles(datos, cat):
    calc = H.calcular(datos, cat)
    return [p for p in datos["poderes"] if p in cat["poder"] and p not in calc["bloqueados"]]


def sincronizar_mazo(p, cat):
    """El mazo sale de los Poderes de la hoja: añade los nuevos y quita los perdidos."""
    validas = cartas_disponibles(p.datos, cat)
    m = p.mazo
    antes = (m.mano, m.activas, m.reserva)
    for zona in ("mano", "activas", "reserva"):
        setattr(m, zona, [x for x in getattr(m, zona) if x in validas])
    for x in validas:
        if x not in m.mano + m.activas + m.reserva:
            pasiva = cat["poder"][x]["duracion"]["tipo"] == "pasiva"
            (m.activas if pasiva else m.mano).append(x)
    if antes != (m.mano, m.activas, m.reserva):
        m.save()


def guardar(c, p, accion_, cambios, aviso=True):
    """Aplica cambios directos a la hoja y los audita. Solo anota lo que cambió de verdad."""
    reales = [(k, p.datos.get(k), v) for k, v in cambios.items() if p.datos.get(k) != v]
    if not reales:
        return
    p.datos = {**p.datos, **cambios}
    p.save()
    c.auditar(accion_, p.nombre, reales, p)
    if aviso:
        c.avisar("personaje", p.id)


@accion("personaje.crear")
def personaje_crear(c):
    tipo = c.datos.get("tipo", "vampiro")
    if tipo not in ("vampiro", "mortal"):
        raise ErrorAccion("Tipo de personaje desconocido.")
    if not c.gm and c.partida.personajes.filter(dueno=c.usuario).count() >= 10:
        raise ErrorAccion("Has llegado al máximo de diez personajes.")
    p = Personaje.objects.create(partida=c.partida, nombre=c.texto("nombre"), color=c.color("#b3202c"),
                                 dueno=None if c.gm else c.usuario, datos=H.hoja_nueva(tipo))
    Mazo.objects.create(personaje=p)
    c.auditar("Creó un personaje", p.nombre, personaje=p)
    c.avisar("personaje", p.id)
    return {"id": p.id}


@accion("personaje.borrar")
def personaje_borrar(c):
    p = c.personaje()
    c.auditar("Borró un personaje", p.nombre, [("hoja", p.datos, None)], p)
    c.avisar("personaje", p.id)
    c.avisar("tablero")
    p.delete()


@accion("personaje.renombrar")
def personaje_renombrar(c):
    p = c.personaje()
    nombre, color = c.texto("nombre"), c.color(p.color)
    cambios = [x for x in (("nombre", p.nombre, nombre), ("color", p.color, color)) if x[1] != x[2]]
    if cambios:
        p.nombre, p.color = nombre, color
        p.save()
        p.fichas.update(nombre=nombre, color=color)
        c.auditar("Cambió el personaje", nombre, cambios, p)
        c.avisar("personaje", p.id)
        c.avisar("tablero")


@accion("personaje.asignar", gm=True)
def personaje_asignar(c):
    p, uid = c.personaje(), c.datos.get("usuario")
    m = c.partida.miembros.select_related("usuario").filter(usuario_id=uid, rol=Miembro.JUGADOR).first() if uid else None
    if uid and not m:
        raise ErrorAccion("Ese jugador no está en la partida.")
    antes = p.dueno.username if p.dueno else "Narrador"
    p.dueno = m.usuario if m else None
    p.save()
    c.auditar("Asignó un personaje", p.nombre, [("jugador", antes, m.usuario.username if m else "Narrador")], p)
    c.avisar("personaje", p.id)
    c.avisar("tablero")


@accion("personaje.editar")
def personaje_editar(c):
    p, ruta = c.personaje(), c.texto("campo")
    nueva, antes, valor = H.editar(p.datos, ruta, c.datos.get("valor"), c.cat)
    if nueva == p.datos:
        return {"datos": nueva}
    cambios = [(ruta, antes, valor)]
    # Cambios arrastrados: por ejemplo, un Clan nuevo que invalida el Depredador
    for k in nueva:
        if k != ruta.partition(".")[0] and nueva[k] != p.datos[k]:
            cambios.append((k, p.datos[k], nueva[k]))
    p.datos = nueva
    p.save()
    sincronizar_mazo(p, c.cat)
    c.auditar("Editó la hoja", p.nombre, cambios, p)
    c.avisar("personaje", p.id)
    return {"datos": nueva}


@accion("personaje.dano", mesa=True)
def personaje_dano(c):
    p = c.personaje()
    registro, tipo = c.datos.get("registro"), c.datos.get("tipo")
    if registro not in ("salud", "voluntad") or tipo not in ("sup", "agr"):
        raise ErrorAccion("Daño no válido.")
    bruto = cantidad = c.entero("cantidad", 1, 30)
    calc = H.calcular(p.datos, c.cat)
    if tipo == "sup" and not c.datos.get("sin_dividir"):
        if registro == "salud" and "dureza" in p.mazo.activas:
            cantidad = max(1, cantidad - calc["disciplinas"].get("fortaleza", {}).get("total", 0))
        cantidad = motor.mitad_arriba(cantidad)
    nuevo = motor.aplicar_dano(p.datos[registro], calc[registro]["max"], cantidad, tipo)
    cambios = {registro: nuevo}
    if registro == "salud" and nuevo["agr"] >= calc["salud"]["max"]:
        cambios["letargo"] = True
    guardar(c, p, "Aplicó daño", cambios)
    c.evento("dano", {"nombre": p.nombre, "registro": registro, "tipo": tipo, "bruto": bruto, "marcado": cantidad,
                      "letargo": bool(cambios.get("letargo"))}, p, secreto=p.dueno_id is None)


# ── Sangre y Ansia ───────────────────────────────────────────────

def es_debil(p, cat):
    return cat["clan"].get(p.datos["clan"], {}).get("sangre_debil", False)


def exigir_vampiro(p):
    if p.datos["tipo"] != "vampiro":
        raise ErrorAccion("Los mortales no Enardecen la Sangre.")
    if p.datos["letargo"]:
        raise ErrorAccion(f"{p.nombre} está en Letargo.")


def controlar_ansia(c, p, veces, nivel=0, letargo=False):
    """Hace los controles y devuelve (resultado, cambios de la hoja)."""
    if not veces:
        return None, {}
    sangre = H.calcular(p.datos, c.cat)["sangre"]
    r = motor.enardecer(p.datos["ansia"], veces, dos_dados=0 < nivel <= sangre["repite"])
    cambios = {"ansia": r["ansia"]}
    if r["ansia"] == 5 and p.datos["resonancia"]["tipo"]:
        cambios["resonancia"] = {"tipo": "", "intensa": False}
    if r["desbordes"]:
        if letargo:
            cambios["letargo"] = r["letargo"] = True
        elif not es_debil(p, c.cat) or tiene_ventaja(p, "sd_bestial", c.cat):
            cambios["frenesi"] = {"tipo": "hambre", "dificultad": 4, "activo": False}
            r["frenesi"] = True
    r["antes"] = p.datos["ansia"]
    return r, cambios


def tiene_ventaja(p, vid, cat):
    return any(v["id"] == vid for v in H.calcular(p.datos, cat)["ventajas"])


def exigir_ansia(p, veces):
    if veces and p.datos["ansia"] >= 5:
        raise ErrorAccion("Con Ansia 5 no puedes Enardecer la Sangre a propósito. Aliméntate antes (pág. 211).")


def pagar_voluntad(p, cantidad, cat, datos=None):
    datos = datos or p.datos
    calc = H.calcular(p.datos, cat)
    if calc["voluntad"]["libre"] < cantidad:
        raise ErrorAccion("No te queda Fuerza de Voluntad suficiente.")
    return motor.aplicar_dano(datos["voluntad"], calc["voluntad"]["max"], cantidad, "sup")


@accion("sangre.don", mesa=True)
def sangre_don(c):
    """Dones de la Sangre que no son Disciplinas (págs. 217-219)."""
    p, don = c.personaje(), c.datos.get("don")
    exigir_vampiro(p)
    d, calc = p.datos, H.calcular(p.datos, c.cat)
    if don == "control":
        veces, titulo, extra = 1, "Control de Enardecimiento", {}
    elif don == "rubor":
        if d["rubor"]:
            raise ErrorAccion("Ya tienes activo el Rubor de la Vida.")
        veces, titulo, extra = 1, "Rubor de la Vida", {"rubor": True}
    elif don in ("reparar", "reparar_agravado"):
        if tiene_ventaja(p, "sd_fragilidad", c.cat):
            raise ErrorAccion("Fragilidad Mortal: no puedes Enardecer la Sangre para curarte.")
        clave = "sup" if don == "reparar" else "agr"
        if not d["salud"][clave]:
            raise ErrorAccion("No tienes ese tipo de daño en la Salud.")
        n = min(d["salud"][clave], calc["sangre"]["repara"] if don == "reparar" else 1)
        veces, titulo = (1, f"Repara {n} de daño superficial") if don == "reparar" else (3, "Repara 1 de daño agravado")
        extra = {"salud": {**d["salud"], clave: d["salud"][clave] - n}}
    else:
        raise ErrorAccion("Don de la Sangre desconocido.")
    exigir_ansia(p, veces)
    r, cambios = controlar_ansia(c, p, veces, letargo=don == "reparar_agravado")
    guardar(c, p, titulo, {**extra, **cambios})
    c.evento("sangre", {"nombre": p.nombre, "titulo": titulo, "control": r}, p, secreto=p.dueno_id is None)


@accion("sangre.alzarse", mesa=True)
def sangre_alzarse(c):
    """Nueva noche: un control al despertar; fallarlo con Ansia 5 es Letargo (pág. 219)."""
    p = c.personaje()
    exigir_vampiro(p)
    retirar_activas(c, p, {"escena", "noche", "libre", "turno", "instantanea"})
    r, cambios = controlar_ansia(c, p, 1, letargo=True)
    guardar(c, p, "Se alzó una nueva noche", {"rubor": False, "frenesi": None, **cambios})
    c.evento("sangre", {"nombre": p.nombre, "titulo": "Se alza una nueva noche", "control": r}, p, secreto=p.dueno_id is None)


@accion("sangre.alimentar", mesa=True)
def sangre_alimentar(c):
    p = c.personaje()
    if p.datos["tipo"] != "vampiro":
        raise ErrorAccion("Los mortales no se alimentan de sangre.")
    fuente = next((f for f in FUENTES if f["id"] == c.datos.get("fuente")), None)
    if not fuente:
        raise ErrorAccion("Elige de qué te alimentas.")
    calc = H.calcular(p.datos, c.cat)
    cantidad = c.entero("cantidad", 1, 5) if c.datos.get("cantidad") is not None else None
    antes = p.datos["ansia"]
    despues = motor.alimentar(antes, calc["potencia"], fuente["id"], cantidad, "suculencia_animal" in p.mazo.activas)
    if tiene_ventaja(p, "sed_matusalen", c.cat) and fuente["clase"] != "vampiro":
        despues = min(antes, max(1, despues))
    # Defectos y Prohibiciones que cobran Fuerza de Voluntad
    peajes, humano = [], fuente["clase"] == "humano"
    if humano and tiene_ventaja(p, "vegano", c.cat):
        peajes.append(("Vegano", 2))
    if fuente["clase"] in ("humano", "bolsa") and p.datos["clan"] == "ventrue" and c.datos.get("fuera_preferencia"):
        peajes.append(("Prohibición Ventrue", calc["sangre"]["severidad"]))
    cambios = {"ansia": despues, "letargo": False}
    if peajes:
        cambios["voluntad"] = pagar_voluntad(p, sum(n for _, n in peajes), c.cat)
    # La sangre fría pierde la Resonancia; la nueva sustituye a la anterior
    res = {"tipo": c.datos.get("resonancia") or "", "intensa": bool(c.datos.get("intensa"))}
    if fuente["clase"] == "animal":
        res = {"tipo": "animal", "intensa": res["intensa"]}
    if fuente["clase"] in ("bolsa", "vampiro"):
        res = {"tipo": "", "intensa": False}
    cambios["resonancia"] = H._resonancia(res, None, None)
    if p.datos["compulsion"] and p.datos["compulsion"].get("nombre") == "Ansia" and despues < antes:
        cambios["compulsion"] = None
    if p.datos["frenesi"] and p.datos["frenesi"]["tipo"] == "hambre" and despues <= 1:
        cambios["frenesi"] = None
    guardar(c, p, "Se alimentó", cambios)
    c.evento("sangre", {"nombre": p.nombre, "titulo": f"Se alimenta: {fuente['nombre'].lower()}", "ansia": [antes, despues],
                        "peajes": [f"{n} (−{v} Voluntad)" for n, v in peajes],
                        "resonancia": cambios["resonancia"]}, p, secreto=p.dueno_id is None)


# ── Cartas de Disciplina ─────────────────────────────────────────

ZONAS = ("mano", "activas", "reserva")


def retirar_activas(c, p, duraciones):
    m = p.mazo
    fuera = [x for x in m.activas if c.cat["poder"].get(x, {}).get("duracion", {}).get("tipo") in duraciones]
    if fuera:
        m.activas = [x for x in m.activas if x not in fuera]
        m.mano = m.mano + fuera
        m.save()
        nombres = [c.cat["poder"][x]["nombre"] for x in fuera]
        c.auditar("Terminó Poderes", p.nombre, [("en juego", nombres, [])], p)
        c.avisar("personaje", p.id)


@accion("carta.mover")
def carta_mover(c):
    """Entre mano y mazo, o de vuelta desde el juego. Entrar en juego exige usarla."""
    p, carta, zona = c.personaje(), c.texto("carta"), c.datos.get("zona")
    m = p.mazo
    origen = next((z for z in ZONAS if carta in getattr(m, z)), None)
    if zona not in ("mano", "reserva") or not origen:
        raise ErrorAccion("Movimiento de carta no válido.")
    if origen == "activas" and c.cat["poder"][carta]["duracion"]["tipo"] == "pasiva":
        raise ErrorAccion("Los Poderes pasivos están siempre en juego.")
    if origen == zona:
        return
    getattr(m, origen).remove(carta)
    getattr(m, zona).append(carta)
    m.save()
    c.auditar("Movió una carta", f"{p.nombre}: {c.cat['poder'][carta]['nombre']}",
              [("zona", {"reserva": "mazo", "activas": "en juego"}.get(origen, origen), {"reserva": "mazo"}.get(zona, zona))], p)
    c.avisar("personaje", p.id)


def objetivo(c):
    """Personaje bajo la ficha señalada. No revela nada de su hoja a quien lo señala."""
    if c.datos.get("ficha") is None:
        return None, ""
    f = c.ficha(solo_visible=True)
    return f.personaje, f.nombre


def con_activas(p):
    return {**p.datos, "activas": p.mazo.activas}


def ansia_dados(p):
    return p.datos["ansia"] if p.datos["tipo"] == "vampiro" else 0


def defensa(c, rasgos, rival):
    """Tirada del oponente: su hoja si la ficha tiene una, o una reserva fija."""
    if rival:
        calc = H.calcular(rival.datos, c.cat)
        n = H.total(H.reserva(rasgos, con_activas(rival), calc, c.cat, con_poder=True))
        if "mente_imperturbable" in rival.mazo.activas and set(rasgos) & {"resolucion", "compostura"}:
            n += calc["disciplinas"]["fortaleza"]["total"]
        r = motor.tirar(n, ansia_dados(rival))
    else:
        r = motor.tirar(c.entero("reserva_rival", 1, 30, 4))
    return r["exitos"]


@accion("carta.usar", mesa=True)
def carta_usar(c):
    """Usa una carta: comprueba el coste, tira la reserva y aplica el Ansia al final."""
    p, pid = c.personaje(), c.texto("carta")
    exigir_vampiro(p)
    m, poder = p.mazo, c.cat["poder"].get(pid)
    if not poder or pid not in m.mano + m.activas:
        raise ErrorAccion("Esa carta no está en tu mano.")
    if poder["disciplina"] not in {d for d in H.calcular(p.datos, c.cat)["disciplinas"]}:
        raise ErrorAccion("Ya no tienes esa Disciplina.")
    dur = poder["duracion"]["tipo"]
    if pid in m.activas and dur != "pasiva":
        raise ErrorAccion(f"{poder['nombre']} ya está en juego.")
    if p.datos["frenesi"] and p.datos["frenesi"]["activo"] and poder["disciplina"] not in ("celeridad", "fortaleza", "potencia"):
        raise ErrorAccion("En Frenesí solo puedes usar Disciplinas físicas (pág. 220).")
    if pid == "fascinacion" and "atemorizar" in m.activas or pid == "atemorizar" and "fascinacion" in m.activas:
        raise ErrorAccion("Fascinación y Atemorizar no pueden estar activos a la vez (pág. 267).")

    coste = poder["coste"]
    veces = c.entero("coste", coste["min"], coste["max"], coste["min"])
    exigir_ansia(p, veces)
    cambios = {}
    gasta_voluntad = coste["voluntad_opcional"] if c.datos.get("gastar_voluntad") else 0
    if gasta_voluntad:
        cambios["voluntad"] = pagar_voluntad(p, gasta_voluntad, c.cat)
    if coste["maculas"]:
        cambios["maculas"] = min(10, p.datos["maculas"] + coste["maculas"])

    rival, nombre_rival = objetivo(c)
    rival = Personaje.objects.select_related("mazo").get(id=rival.id) if rival else None
    tirada, partes = None, []
    if poder["reserva"] and not c.datos.get("sin_tirada"):
        calc = H.calcular(p.datos, c.cat)
        partes = H.reserva(poder["reserva"], con_activas(p), calc, c.cat, con_poder=True)
        modificador = c.entero("modificador", -15, 15, 0)
        if modificador:
            partes.append({"nombre": "Modificador", "valor": modificador})
        if poder["contra"]:
            dificultad = defensa(c, poder["contra"], rival)
        elif poder["dificultad"] == "2+potencia":
            dificultad = 2 + calc["potencia"]
        else:
            dificultad = c.entero("dificultad", 1, 15, poder["dificultad"] or 2)
        tirada = {**motor.tirar(H.total(partes), ansia_dados(p), dificultad), "contienda": bool(poder["contra"])}

    control, sangre = controlar_ansia(c, p, veces, nivel=poder["nivel"] if poder["tipo"] == "poder" else 0)
    guardar(c, p, f"Usó {poder['nombre']}", {**cambios, **sangre})
    if pid in m.mano and dur in ("escena", "noche", "libre") and not (tirada and not tirada["victoria"]):
        m.mano.remove(pid)
        m.activas.append(pid)
        m.save()
        c.auditar("Puso en juego una carta", f"{p.nombre}: {poder['nombre']}", [("zona", "mano", "en juego")], p)
    c.avisar("personaje", p.id)
    c.evento("carta", {"nombre": p.nombre, "carta": pid, "titulo": poder["nombre"], "disciplina": poder["disciplina"],
                       "nivel": poder["nivel"], "objetivo": nombre_rival, "partes": partes, "tirada": tirada, "control": control,
                       "voluntad": gasta_voluntad, "maculas": coste["maculas"]},
             p, secreto=bool(c.datos.get("secreto")))


# ── Tiradas ──────────────────────────────────────────────────────

@accion("tirar", mesa=True)
def tirar(c):
    p = c.personaje()
    rasgos = c.datos.get("rasgos")
    conocidos = {*H.ATRIBUTOS, *H.HABILIDADES, *c.cat["disciplina"]}
    if not isinstance(rasgos, list) or not 1 <= len(rasgos) <= 3 or not all(isinstance(r, str) and r in conocidos for r in rasgos):
        raise ErrorAccion("Elige los rasgos de la tirada.")
    calc = H.calcular(p.datos, c.cat)
    partes = H.reserva(rasgos, con_activas(p), calc, c.cat)
    esp = c.datos.get("especialidad")
    if esp:
        if not any(e["nombre"] == esp and e["habilidad"] in rasgos for e in calc["especialidades"]):
            raise ErrorAccion("Esa Especialidad no se aplica a esta tirada.")
        partes.append({"nombre": f"Especialidad: {esp}", "valor": 1})
    if c.datos.get("compulsion") and p.datos["compulsion"]:
        partes.append({"nombre": "Compulsión", "valor": -2})
    modificador = c.entero("modificador", -15, 15, 0)
    if modificador:
        partes.append({"nombre": "Modificador", "valor": modificador})
    control, sangre = None, {}
    if c.datos.get("arrebato"):
        exigir_vampiro(p)
        if not calc["sangre"]["arrebato"]:
            raise ErrorAccion("Los Sangre Débil no pueden usar Arrebato de Sangre.")
        if not any(r in H.ATRIBUTOS for r in rasgos):
            raise ErrorAccion("El Arrebato de Sangre necesita un Atributo en la reserva.")
        exigir_ansia(p, 1)
        partes.append({"nombre": "Arrebato de Sangre", "valor": calc["sangre"]["arrebato"]})
        control, sangre = controlar_ansia(c, p, 1)
    r = motor.tirar(H.total(partes), ansia_dados(p), c.entero("dificultad", 1, 15, 2))
    if sangre:
        guardar(c, p, "Usó Arrebato de Sangre", sangre)
    c.evento("tirada", {"nombre": p.nombre, "titulo": c.texto("titulo", 80, False), "partes": partes, "tirada": r, "control": control},
             p, secreto=bool(c.datos.get("secreto")))


@accion("tirada.repetir", mesa=True)
def tirada_repetir(c):
    """Gasta 1 de Voluntad para repetir hasta tres dados normales. Una vez por tirada."""
    e = Evento.objects.select_related("personaje__mazo").filter(id=c.datos.get("evento"), partida=c.partida, autor=c.usuario).first()
    tirada = e.datos.get("tirada") if e else None
    if not tirada or not e.personaje or e.datos.get("sin_voluntad"):
        raise ErrorAccion("Esa tirada no se puede repetir.")
    if e.datos.get("repetida"):
        raise ErrorAccion("Ya repetiste esa tirada.")
    p = e.personaje
    if not (c.gm or p.dueno_id == c.usuario.id):
        raise ErrorAccion("Ese personaje no es tuyo.")
    if p.datos["frenesi"] and p.datos["frenesi"]["activo"]:
        raise ErrorAccion("En Frenesí no puedes repetir dados (pág. 220).")
    indices = c.datos.get("dados")
    if not isinstance(indices, list) or not all(isinstance(i, int) and not isinstance(i, bool) for i in indices):
        raise ErrorAccion("Elige qué dados repetir.")
    voluntad = pagar_voluntad(p, 1, c.cat)
    e.datos = {**e.datos, "tirada": {**tirada, **motor.repetir(tirada, indices)}, "repetida": sorted(set(indices))}
    # Si la carta falló y ahora acierta, entra en juego
    pid = e.datos.get("carta")
    if pid and e.datos["tirada"]["victoria"] and pid in p.mazo.mano and \
            c.cat["poder"].get(pid, {}).get("duracion", {}).get("tipo") in ("escena", "noche", "libre"):
        p.mazo.mano.remove(pid)
        p.mazo.activas.append(pid)
        p.mazo.save()
    e.save()
    guardar(c, p, "Repitió dados con Voluntad", {"voluntad": voluntad})
    c.avisar("personaje", p.id)
    c.avisar("evento", e.id)


@accion("compulsion.tirar", mesa=True)
def compulsion_tirar(c):
    p = c.personaje()
    exigir_vampiro(p)
    comp = motor.compulsion_aleatoria(c.cat["clan"].get(p.datos["clan"]))
    guardar(c, p, "Sufrió una Compulsión", {"compulsion": {"nombre": comp["nombre"], "texto": comp["texto"]}})
    c.evento("compulsion", {"nombre": p.nombre, **{"titulo": comp["nombre"], "texto": comp["texto"], "dado": comp["dado"]}}, p,
             secreto=p.dueno_id is None)


@accion("frenesi.provocar", gm=True)
def frenesi_provocar(c):
    p, tipo = c.personaje(), c.datos.get("tipo")
    exigir_vampiro(p)
    if tipo not in ("furia", "hambre", "terror"):
        raise ErrorAccion("Tipo de Frenesí desconocido.")
    guardar(c, p, "Pidió una prueba de Frenesí", {"frenesi": {"tipo": tipo, "dificultad": c.entero("dificultad", 1, 10, 2), "activo": False}})


@accion("frenesi.resolver", mesa=True)
def frenesi_resolver(c):
    p = c.personaje()
    f = p.datos["frenesi"]
    if not f or f["activo"]:
        raise ErrorAccion("No hay ninguna prueba de Frenesí pendiente.")
    if c.datos.get("cabalgar"):
        guardar(c, p, "Cabalgó la ola", {"frenesi": {**f, "activo": True}})
        c.evento("frenesi", {"nombre": p.nombre, "titulo": f"Cabalga la ola: Frenesí de {f['tipo']}"}, p, secreto=p.dueno_id is None)
        return
    calc = H.calcular(p.datos, c.cat)
    partes = [{"nombre": "Fuerza de Voluntad", "valor": max(1, calc["voluntad"]["libre"])},
              {"nombre": "Un tercio de la Humanidad", "valor": calc["humanidad"] // 3}]
    if f["tipo"] == "furia" and p.datos["clan"] == "brujah":
        partes.append({"nombre": "Prohibición Brujah", "valor": -calc["sangre"]["severidad"]})
    r = motor.tirar(H.total(partes), 0, f["dificultad"])  # nunca lleva dados de Ansia
    guardar(c, p, "Resistió el Frenesí" if r["victoria"] else "Cayó en Frenesí",
            {"frenesi": None if r["victoria"] else {**f, "activo": True}})
    c.evento("frenesi", {"nombre": p.nombre, "titulo": f"Frenesí de {f['tipo']}: " + ("resiste" if r["victoria"] else "cae"),
                         "partes": partes, "tirada": r, "sin_voluntad": True}, p, secreto=p.dueno_id is None)


@accion("remordimiento", mesa=True)
def remordimiento(c):
    """Al final de la sesión: un dado por casilla vacía del registro (pág. 239)."""
    p = c.personaje()
    exigir_vampiro(p)
    if not p.datos["maculas"]:
        raise ErrorAccion("No tienes Máculas.")
    calc = H.calcular(p.datos, c.cat)
    r = motor.tirar(max(1, 10 - calc["humanidad"] - p.datos["maculas"]), 0, 1)
    cambios = {"maculas": 0}
    if not r["victoria"]:
        cambios["humanidad"] = max(0, p.datos["humanidad"] - 1)
    guardar(c, p, "Prueba de Remordimiento", cambios)
    c.evento("frenesi", {"nombre": p.nombre, "titulo": "Remordimiento: " + ("conserva su Humanidad" if r["victoria"] else "pierde 1 de Humanidad"),
                         "tirada": r, "sin_voluntad": True}, p, secreto=p.dueno_id is None)


@accion("chat")
def chat(c):
    c.evento("chat", {"texto": c.texto("texto", 1000)}, secreto=bool(c.datos.get("secreto")))


# ── Tablero ──────────────────────────────────────────────────────

@accion("mapa.crear", gm=True)
def mapa_crear(c):
    m = Mapa.objects.create(partida=c.partida, nombre=c.texto("nombre"))
    activar(c, m)


def activar(c, m):
    antes = c.partida.mapa_activo.nombre if c.partida.mapa_activo else None
    c.partida.mapa_activo = m
    c.partida.save()
    c.auditar("Cambió el mapa activo", m.nombre, [("mapa", antes, m.nombre)])
    c.avisar("tablero")


def mapa_de(c):
    m = c.partida.mapas.defer("imagen").filter(id=c.datos.get("mapa")).first()
    if not m:
        raise ErrorAccion("Ese mapa no existe.")
    return m


@accion("mapa.activar", gm=True)
def mapa_activar(c):
    activar(c, mapa_de(c))


@accion("mapa.editar", gm=True)
def mapa_editar(c):
    m = mapa_de(c)
    nuevo = {"nombre": c.texto("nombre") if "nombre" in c.datos else m.nombre,
             "casilla": c.entero("casilla", 20, 300, m.casilla), "cuadricula": bool(c.datos.get("cuadricula", m.cuadricula))}
    cambios = [(k, getattr(m, k), v) for k, v in nuevo.items() if getattr(m, k) != v]
    if cambios:
        for k, v in nuevo.items():
            setattr(m, k, v)
        m.save(update_fields=list(nuevo))
        c.auditar("Editó el mapa", m.nombre, cambios)
        c.avisar("tablero")


@accion("mapa.borrar", gm=True)
def mapa_borrar(c):
    m = mapa_de(c)
    c.auditar("Borró un mapa", m.nombre)
    m.delete()
    c.avisar("tablero")


def coordenada(c, campo, limite):
    v = c.datos.get(campo)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
        raise ErrorAccion("Posición no válida.")
    return float(min(max(0, v), limite))


@accion("ficha.crear", mesa=True)
def ficha_crear(c):
    m = c.partida.mapa_activo
    if not m:
        raise ErrorAccion("No hay ningún mapa activo.")
    p = c.personaje() if c.datos.get("personaje") is not None else None
    if not p and not c.gm:
        raise ErrorAccion("Solo puedes poner en el tablero a tus personajes.")
    if p and p.dueno_id and m.fichas.filter(personaje=p).exists():
        raise ErrorAccion(f"{p.nombre} ya está en el tablero.")
    if m.fichas.count() >= 200:
        raise ErrorAccion("El mapa está lleno.")
    f = Ficha.objects.create(mapa=m, personaje=p, nombre=p.nombre if p else c.texto("nombre"), color=p.color if p else c.color("#6b6b76"),
                             x=coordenada(c, "x", m.ancho), y=coordenada(c, "y", m.alto), tamano=c.entero("tamano", 1, 6, 1),
                             oculta=c.gm and bool(c.datos.get("oculta")))
    c.auditar("Puso una ficha", f.nombre, personaje=p)
    c.avisar("ficha", f.id)


@accion("ficha.mover", mesa=True)
def ficha_mover(c):
    f = c.ficha()
    antes = [round(f.x), round(f.y)]
    f.x, f.y = coordenada(c, "x", f.mapa.ancho), coordenada(c, "y", f.mapa.alto)
    f.save(update_fields=["x", "y"])
    c.auditar("Movió una ficha", f.nombre, [("posición", antes, [round(f.x), round(f.y)])], f.personaje)
    c.avisar("ficha", f.id)


@accion("ficha.editar", gm=True)
def ficha_editar(c):
    f = c.ficha()
    nuevo = {"oculta": bool(c.datos.get("oculta", f.oculta)), "tamano": c.entero("tamano", 1, 6, f.tamano)}
    cambios = [(k, getattr(f, k), v) for k, v in nuevo.items() if getattr(f, k) != v]
    if cambios:
        f.oculta, f.tamano = nuevo["oculta"], nuevo["tamano"]
        f.save()
        c.auditar("Editó una ficha", f.nombre, cambios, f.personaje if not f.oculta else None)
        c.avisar("ficha", f.id)


@accion("ficha.borrar", mesa=True)
def ficha_borrar(c):
    f = c.ficha()
    c.auditar("Quitó una ficha", f.nombre, personaje=f.personaje)
    c.avisar("ficha", f.id)
    f.delete()


# ── Homebrew ─────────────────────────────────────────────────────

@accion("homebrew.guardar", gm=True)
def homebrew_guardar(c):
    clave, d = c.datos.get("clave"), c.datos.get("contenido")
    hb = c.partida.homebrew.filter(clave=clave).first() if clave else None
    if clave and not hb:
        raise ErrorAccion("Ese contenido ya no existe.")
    tipo = hb.tipo if hb else c.datos.get("tipo")
    datos = HB.validar(tipo, d, c.cat)
    if hb:
        cambios = [(k, hb.datos.get(k), v) for k, v in datos.items() if hb.datos.get(k) != v]
        hb.datos = datos
        hb.save()
    else:
        cambios, base, n = [], HB.generar_clave(datos["nombre"]), 2
        clave = base
        while c.partida.homebrew.filter(clave=clave).exists():
            clave, n = f"{base}_{n}", n + 1
        Homebrew.objects.create(partida=c.partida, tipo=tipo, clave=clave, datos=datos)
    refrescar_catalogo(c)
    c.auditar("Editó homebrew" if hb else "Añadió homebrew", f"{HB.TIPOS[tipo]}: {datos['nombre']}", cambios)
    return {"clave": clave}


def refrescar_catalogo(c):
    c._cat = None
    for p in c.partida.personajes.select_related("mazo"):
        sincronizar_mazo(p, c.cat)
    c.avisar("catalogo")


def usa(valor, clave):
    """¿Aparece esta clave en cualquier parte de una estructura JSON?"""
    if isinstance(valor, dict):
        return clave in valor or any(usa(v, clave) for v in valor.values())
    if isinstance(valor, list):
        return any(usa(v, clave) for v in valor)
    return valor == clave


@accion("homebrew.borrar", gm=True)
def homebrew_borrar(c):
    hb = c.partida.homebrew.filter(clave=c.texto("clave")).first()
    if not hb:
        raise ErrorAccion("Ese contenido ya no existe.")
    usos = [p.nombre for p in c.partida.personajes.all() if usa(p.datos, hb.clave)]
    usos += [x.datos["nombre"] for x in c.partida.homebrew.exclude(id=hb.id) if usa(x.datos, hb.clave)]
    if usos:
        raise ErrorAccion(f"Todavía lo usa: {', '.join(usos[:5])}. Quítalo de ahí primero.")
    c.auditar("Borró homebrew", f"{HB.TIPOS[hb.tipo]}: {hb.datos['nombre']}", [("contenido", hb.datos, None)])
    hb.delete()
    refrescar_catalogo(c)
