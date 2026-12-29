"""Hoja de personaje: valores por defecto, edición validada y cálculo automático.

La hoja guarda solo lo que el jugador elige. Todo lo que otorgan el Clan y el
tipo de Depredador se calcula al vuelo, de modo que cambiar de opción retira lo
anterior y añade lo nuevo sin dejar restos.
"""
import copy

from .catalogo import ATRIBUTOS, GENERACION, HABILIDADES, POTENCIA


class ErrorHoja(ValueError):
    """Cambio no permitido por las reglas; el mensaje se muestra al jugador."""


def hoja_nueva(tipo="vampiro"):
    return {
        "tipo": tipo, "concepto": "", "ambicion": "", "deseo": "", "sire": "", "notas": "",
        "clan": "", "depredador": "", "generacion": 13,
        "atributos": {a: 2 if tipo == "vampiro" else 1 for a in ATRIBUTOS},
        "habilidades": {h: 0 for h in HABILIDADES},
        "especialidades": [], "ventajas": [], "convicciones": [],
        "elecciones": {"clan": {}, "depredador": {}, "principal": "", "secundaria": ""},
        "disciplinas": {}, "poderes": [],
        "humanidad": 7, "maculas": 0, "potencia": 1,
        "ansia": 1 if tipo == "vampiro" else 0,
        "salud": {"sup": 0, "agr": 0}, "voluntad": {"sup": 0, "agr": 0},
        "resonancia": {"tipo": "", "intensa": False},
        "compulsion": None, "frenesi": None, "letargo": False, "rubor": False, "px": 0,
    }


# ── Validación de cada campo editable ────────────────────────────

def _texto(maximo):
    def validar(v, _h, _c):
        if not isinstance(v, str):
            raise ErrorHoja("Se esperaba un texto.")
        return v.strip()[:maximo]
    return validar


def _entero(minimo, maximo):
    def validar(v, _h, _c):
        if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= maximo:
            raise ErrorHoja(f"El valor debe estar entre {minimo} y {maximo}.")
        return v
    return validar


def _booleano(v, _h, _c):
    if not isinstance(v, bool):
        raise ErrorHoja("Se esperaba sí o no.")
    return v


def _clan(v, _h, cat):
    if v and v not in cat["clan"]:
        raise ErrorHoja("Ese Clan no existe en esta partida.")
    return v


def _depredador(v, hoja, cat):
    if not v:
        return ""
    dep = cat["depredador"].get(v)
    if not dep:
        raise ErrorHoja("Ese tipo de Depredador no existe en esta partida.")
    clan = cat["clan"].get(hoja["clan"], {})
    if clan.get("sangre_debil"):
        raise ErrorHoja("Los Sangre Débil no eligen tipo de Depredador (pág. 149).")
    if hoja["clan"] in dep.get("clanes_vetados", []):
        raise ErrorHoja(f"El Clan {clan.get('nombre', '')} no puede ser {dep['nombre']}.")
    if hoja["potencia"] > dep.get("potencia_max", 10):
        raise ErrorHoja(f"{dep['nombre']} exige Potencia de Sangre {dep['potencia_max']} o menor.")
    return v


def _lista(campos, maximo=40):
    """Lista de objetos con campos {nombre: función(valor, catálogo)}."""
    def validar(v, _h, cat):
        if not isinstance(v, list) or len(v) > maximo or not all(isinstance(x, dict) for x in v):
            raise ErrorHoja("Lista no válida.")
        return [{k: f(x.get(k), cat) for k, f in campos.items()} for x in v]
    return validar


def _txt(maximo, obligatorio=False):
    def f(v, _c):
        v = v.strip()[:maximo] if isinstance(v, str) else ""
        if obligatorio and not v:
            raise ErrorHoja("Falta un nombre.")
        return v
    return f


def _habilidad(v, _c):
    if v not in HABILIDADES:
        raise ErrorHoja("Habilidad desconocida.")
    return v


def _ventajas(v, hoja, cat):
    limpias = _lista({"id": _txt(60, True), "puntos": lambda p, _c: p, "nota": _txt(120)})(v, hoja, cat)
    vetadas = cat["clan"].get(hoja["clan"], {}).get("ventajas_vetadas", [])
    for x in limpias:
        ficha = cat["ventaja"].get(x["id"])
        if not ficha:
            raise ErrorHoja("Esa Ventaja no existe en esta partida.")
        if isinstance(x["puntos"], bool) or x["puntos"] not in ficha["puntos"]:
            raise ErrorHoja(f"{ficha['nombre']} no admite {x['puntos']} puntos.")
        if x["id"] in vetadas:
            raise ErrorHoja(f"Tu Clan no puede tener {ficha['nombre']}.")
    return limpias


def _poderes(v, hoja, cat):
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v) or len(set(v)) != len(v):
        raise ErrorHoja("Lista de Poderes no válida.")
    previos = set(hoja["poderes"])
    prueba = {**hoja, "poderes": v}
    for pid in v:
        if pid in previos:
            continue  # lo que ya tenía se marca como bloqueado, no impide guardar
        motivo = motivo_bloqueo(pid, prueba, cat)
        if motivo:
            raise ErrorHoja(motivo)
    totales = calcular(prueba, cat)["disciplinas"]
    for disc, total in totales.items():
        antes = _contar(hoja["poderes"], disc, cat)
        ahora = _contar(v, disc, cat)
        if disc != "alquimia" and ahora > total["total"] and ahora > antes:
            raise ErrorHoja(f"Ya tienes un Poder por cada punto de {total['nombre']}.")
    return v


def _contar(poderes, disciplina, cat):
    return sum(1 for p in poderes if (x := cat["poder"].get(p)) and x["disciplina"] == disciplina and x["tipo"] == "poder")


def _elecciones(v, _hoja, cat):
    if not isinstance(v, dict):
        raise ErrorHoja("Elección no válida.")
    salida = {"clan": {}, "depredador": {}, "principal": "", "secundaria": ""}
    for origen in ("clan", "depredador"):
        for clave, valor in (v.get(origen) or {}).items():
            if not str(clave).isdigit():
                raise ErrorHoja("Elección no válida.")
            if isinstance(valor, dict):
                if not all(isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= 5 for n in valor.values()):
                    raise ErrorHoja("Reparto no válido.")
                salida[origen][str(clave)] = {str(k): n for k, n in valor.items()}
            elif isinstance(valor, int) and not isinstance(valor, bool) and valor >= 0:
                salida[origen][str(clave)] = valor
            else:
                raise ErrorHoja("Elección no válida.")
    for k in ("principal", "secundaria"):
        d = v.get(k) or ""
        if d and d not in cat["disciplina"]:
            raise ErrorHoja("Esa Disciplina no existe en esta partida.")
        salida[k] = d
    if salida["principal"] and salida["principal"] == salida["secundaria"]:
        raise ErrorHoja("Reparte los puntos entre dos Disciplinas distintas.")
    return salida


def _registro(rasgo):
    def validar(v, hoja, cat):
        if not isinstance(v, dict):
            raise ErrorHoja("Registro no válido.")
        maximo = calcular(hoja, cat)[rasgo]["max"]
        sup, agr = v.get("sup"), v.get("agr")
        if not all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in (sup, agr)) or sup + agr > maximo:
            raise ErrorHoja(f"El registro admite como mucho {maximo} niveles de daño.")
        return {"sup": sup, "agr": agr}
    return validar


def _resonancia(v, _h, _c):
    from .catalogo import RESONANCIAS
    if not isinstance(v, dict) or v.get("tipo") not in ("", *RESONANCIAS):
        raise ErrorHoja("Resonancia desconocida.")
    return {"tipo": v["tipo"], "intensa": bool(v.get("intensa"))}


def _generacion(v, h, c):
    v = _entero(4, 16)(v, h, c)
    debil = c["clan"].get(h["clan"], {}).get("sangre_debil", False)
    if h["clan"] and debil != (v >= 14):
        raise ErrorHoja("Las Generaciones 14ª a 16ª son de los Sangre Débil, y solo de ellos.")
    return v


CAMPOS = {
    "concepto": _texto(120), "ambicion": _texto(200), "deseo": _texto(200), "sire": _texto(80), "notas": _texto(6000),
    "clan": _clan, "depredador": _depredador, "generacion": _generacion,
    "elecciones": _elecciones, "poderes": _poderes, "ventajas": _ventajas,
    "especialidades": _lista({"habilidad": _habilidad, "nombre": _txt(60, True)}),
    "convicciones": _lista({"conviccion": _txt(200), "piedra": _txt(120)}, 5),
    "humanidad": _entero(0, 10), "maculas": _entero(0, 10), "potencia": _entero(0, 10), "ansia": _entero(0, 5),
    "salud": _registro("salud"), "voluntad": _registro("voluntad"), "resonancia": _resonancia,
    "letargo": _booleano, "rubor": _booleano, "px": _entero(0, 9999),
}


def editar(hoja, ruta, valor, cat):
    """Devuelve (hoja nueva, valor anterior, valor nuevo) para un campo o subcampo."""
    nueva = copy.deepcopy(hoja)
    grupo, _, clave = ruta.partition(".")
    if grupo in ("atributos", "habilidades", "disciplinas") and clave:
        conocidos = {"atributos": ATRIBUTOS, "habilidades": HABILIDADES, "disciplinas": cat["disciplina"]}[grupo]
        if clave not in conocidos:
            raise ErrorHoja("Rasgo desconocido.")
        valor = _entero(1 if grupo == "atributos" else 0, 5)(valor, hoja, cat)
        antes = nueva[grupo].get(clave, 0)
        nueva[grupo][clave] = valor
    elif ruta in ("compulsion", "frenesi") and valor is None:
        antes, nueva[ruta] = nueva[ruta], None
    elif ruta in CAMPOS:
        antes = nueva[ruta]
        valor = nueva[ruta] = CAMPOS[ruta](valor, hoja, cat)
        if ruta == "clan" and antes != valor:
            _al_cambiar_clan(nueva, cat)
        if ruta == "depredador" and antes != valor:
            nueva["elecciones"]["depredador"] = {}
    else:
        raise ErrorHoja(f"El campo «{ruta}» no se puede editar.")
    _ajustar_registros(nueva, cat)
    return nueva, antes, valor


def _al_cambiar_clan(h, cat):
    clan = cat["clan"].get(h["clan"], {})
    h["elecciones"]["clan"] = {}
    propias = clan.get("disciplinas", [])
    if clan.get("sangre_debil") or (propias and not clan.get("disciplinas_libres")):
        for k in ("principal", "secundaria"):
            if clan.get("sangre_debil") or h["elecciones"][k] not in propias:
                h["elecciones"][k] = ""
    if clan.get("sangre_debil"):
        h["depredador"], h["elecciones"]["depredador"] = "", {}
        h["generacion"] = max(14, h["generacion"])
    elif h["clan"]:
        h["generacion"] = min(13, h["generacion"])
    dep = cat["depredador"].get(h["depredador"], {})
    if h["clan"] in dep.get("clanes_vetados", []):
        h["depredador"], h["elecciones"]["depredador"] = "", {}
    vetadas = clan.get("ventajas_vetadas", [])
    h["ventajas"] = [v for v in h["ventajas"] if v["id"] not in vetadas]


def _ajustar_registros(h, cat):
    """Si baja el máximo de Salud o Voluntad, el daño marcado no puede excederlo."""
    c = calcular(h, cat)
    for r in ("salud", "voluntad"):
        maximo = c[r]["max"]
        agr = min(h[r]["agr"], maximo)
        h[r] = {"agr": agr, "sup": min(h[r]["sup"], maximo - agr)}


# ── Cálculo ──────────────────────────────────────────────────────

def _opciones(efecto, hoja):
    return [(i, o) for i, o in enumerate(efecto.get("opciones", []))
            if not o.get("clanes") or hoja["clan"] in o["clanes"]]


def _efectos(hoja, cat):
    """Resuelve los efectos de Clan y Depredador según las elecciones hechas."""
    for origen in ("clan", "depredador"):
        fuente = cat[origen].get(hoja[origen])
        if not fuente:
            continue
        elegido = hoja["elecciones"].get(origen, {})
        for i, ef in enumerate(fuente.get("efectos", [])):
            ops = _opciones(ef, hoja)
            eleccion = elegido.get(str(i))
            if ef["tipo"] == "reparto":
                reparto = eleccion if isinstance(eleccion, dict) else {}
                gastado, resuelto = 0, []
                for _, o in ops:
                    n = min(reparto.get(o["id"], 0), ef["puntos"] - gastado)
                    if n > 0:
                        gastado += n
                        resuelto.append({"id": o["id"], "puntos": n, "nota": o.get("nota", "")})
                yield fuente["nombre"], origen, i, ef, ops, resuelto, gastado == ef["puntos"]
            elif ef["tipo"] in ("humanidad", "potencia"):
                yield fuente["nombre"], origen, i, ef, ops, None, True
            else:
                validas = dict(ops)
                sola = ops[0][1] if len(ops) == 1 else None
                opcion = validas.get(eleccion) if isinstance(eleccion, int) else None
                yield fuente["nombre"], origen, i, ef, ops, opcion or sola, bool(opcion or sola)


def calcular(hoja, cat):
    """Todo lo derivado: totales, Ventajas automáticas, Severidad, avisos…"""
    clan = cat["clan"].get(hoja["clan"], {})
    es_vampiro = hoja["tipo"] == "vampiro"
    habilidades, disciplinas = dict(hoja["habilidades"]), {}
    ventajas = [{**v, "origen": ""} for v in hoja["ventajas"]]
    especialidades = [{**e, "origen": ""} for e in hoja["especialidades"]]
    humanidad, potencia, pendientes = hoja["humanidad"], hoja["potencia"], []

    def sumar(disc, n, origen):
        if disc in cat["disciplina"] and n:
            d = disciplinas.setdefault(disc, {"nombre": cat["disciplina"][disc]["nombre"], "total": 0, "partes": []})
            d["total"] = min(5, d["total"] + n)
            d["partes"].append({"origen": origen, "puntos": n})

    if es_vampiro:
        sumar(hoja["elecciones"].get("principal"), 2, "Clan")
        sumar(hoja["elecciones"].get("secundaria"), 1, "Clan")
    for disc, n in hoja["disciplinas"].items():
        sumar(disc, n, "Experiencia")

    for nombre, origen, i, ef, ops, resuelto, completo in _efectos(hoja, cat) if es_vampiro else ():
        if not completo:
            pendientes.append({"origen": origen, "indice": i, "nombre": nombre, "tipo": ef["tipo"],
                               "puntos": ef.get("puntos", 0)})
        if ef["tipo"] == "humanidad":
            humanidad += ef["valor"]
        elif ef["tipo"] == "potencia":
            potencia += ef["valor"]
        elif not resuelto:
            continue
        elif ef["tipo"] == "disciplina":
            sumar(resuelto["id"], ef.get("puntos", 1), nombre)
        elif ef["tipo"] == "especialidad":
            especialidades.append({"habilidad": resuelto["habilidad"], "nombre": resuelto["nombre"], "origen": nombre})
            # Especialidad en una Habilidad que no tienes: ganas un punto en ella (pág. 149)
            habilidades[resuelto["habilidad"]] = max(1, habilidades.get(resuelto["habilidad"], 0))
        else:
            for v in resuelto if isinstance(resuelto, list) else [resuelto]:
                ventajas.append({"id": v["id"], "puntos": v["puntos"], "nota": v.get("nota", ""), "origen": nombre})

    ids = {v["id"] for v in ventajas}
    if "sd_alquimista" in ids:
        sumar("alquimia", 1, "Alquimista de Sangre Débil")
    if "arcaico" in ids:
        habilidades["tecnologia"] = 0
    if "analfabeto" in ids:
        for h in ("academicismo", "ciencias"):
            habilidades[h] = min(1, habilidades[h])

    minimo, maximo = GENERACION[hoja["generacion"]]
    potencia = max(minimo, min(maximo, potencia)) if es_vampiro else 0
    humanidad = max(0, min(10, humanidad))
    a = hoja["atributos"]
    tiene = lambda p: es_vampiro and p in hoja["poderes"] and _nivel_ok(p, disciplinas, cat)  # noqa: E731
    salud = a["resistencia"] + 3 + (disciplinas["fortaleza"]["total"] if tiene("resiliencia") else 0)
    voluntad = a["compostura"] + a["resolucion"]
    arrebato, repara, bono, repite, severidad, *_ = POTENCIA[potencia]

    def registro(nombre, maximo_):
        r = hoja[nombre]
        return {"max": maximo_, "libre": max(0, maximo_ - r["sup"] - r["agr"]), "impedido": r["sup"] + r["agr"] >= maximo_}

    parcial = {
        "habilidades": habilidades, "disciplinas": disciplinas, "ventajas": ventajas, "especialidades": especialidades,
        "humanidad": humanidad, "potencia": potencia, "salud": registro("salud", salud), "voluntad": registro("voluntad", voluntad),
        "sangre": {"arrebato": arrebato, "repara": repara, "bono": bono, "repite": repite, "severidad": severidad},
        "prohibicion": _con_severidad(clan.get("prohibicion", ""), severidad),
        "compulsion_clan": clan.get("compulsion"),
        "abrumado": hoja["maculas"] > 10 - humanidad,
        "pendientes": pendientes,
    }
    parcial["bloqueados"] = {p: m for p in hoja["poderes"] if (m := _motivo(p, disciplinas, hoja["poderes"], cat))}
    parcial["avisos"] = _avisos(hoja, parcial, cat, clan) if es_vampiro else []
    return parcial


def _con_severidad(texto, sev):
    if sev == 1:
        for plural in ("dados", "rasgos"):
            texto = texto.replace(f"{{sev}} {plural}", f"1 {plural[:-1]}")
    return texto.replace("{sev}", str(sev))


def _nivel_ok(pid, disciplinas, cat):
    p = cat["poder"].get(pid)
    return bool(p) and disciplinas.get(p["disciplina"], {}).get("total", 0) >= p["nivel"]


def _motivo(pid, disciplinas, poderes, cat):
    p = cat["poder"].get(pid)
    if not p:
        return "Este Poder ya no existe en la partida."
    nivel = lambda d: disciplinas.get(d, {}).get("total", 0)  # noqa: E731
    nombre = lambda d: cat["disciplina"].get(d, {}).get("nombre", d)  # noqa: E731
    if nivel(p["disciplina"]) < p["nivel"]:
        return f"{p['nombre']} necesita {nombre(p['disciplina'])} {p['nivel']}."
    for d, n in p.get("amalgama", {}).items():
        if nivel(d) < n:
            return f"{p['nombre']} es una Amalgama: necesita {nombre(d)} {n}."
    if p.get("previo") and p["previo"] not in poderes:
        return f"{p['nombre']} necesita antes {cat['poder'].get(p['previo'], {}).get('nombre', p['previo'])}."
    return ""


def motivo_bloqueo(pid, hoja, cat):
    return _motivo(pid, calcular(hoja, cat)["disciplinas"], hoja["poderes"], cat)


def _avisos(hoja, c, cat, clan):
    """Pistas de creación de personaje. Orientan, no bloquean."""
    avisos = []
    if not hoja["clan"]:
        avisos.append("Elige un Clan.")
    elif not clan.get("sangre_debil"):
        if not hoja["depredador"]:
            avisos.append("Elige un tipo de Depredador.")
        if not (hoja["elecciones"]["principal"] and hoja["elecciones"]["secundaria"]):
            avisos.append("Elige tus dos Disciplinas iniciales: 2 puntos en una y 1 en otra.")
    if c["pendientes"]:
        avisos.append("Quedan opciones de Clan o Depredador por elegir.")
    if sorted(hoja["atributos"].values(), reverse=True) != [4, 3, 3, 3, 2, 2, 2, 2, 1] and sum(hoja["atributos"].values()) <= 22:
        avisos.append("Atributos iniciales: uno a 4, tres a 3, cuatro a 2 y uno a 1.")
    for disc, d in c["disciplinas"].items():
        faltan = d["total"] - _contar(hoja["poderes"], disc, cat)
        if disc != "alquimia" and faltan > 0:
            avisos.append(f"Te {'falta 1 Poder' if faltan == 1 else f'faltan {faltan} Poderes'} de {d['nombre']}.")
    propias = [v for v in c["ventajas"] if not v["origen"]]
    clase = lambda v: cat["ventaja"].get(v["id"], {}).get("clase")  # noqa: E731
    gastado = sum(v["puntos"] for v in propias if clase(v) in ("merito", "trasfondo"))
    defectos = sum(v["puntos"] for v in propias if clase(v) == "defecto")
    if gastado != 7:
        avisos.append(f"Ventajas: {gastado} de 7 puntos iniciales.")
    if defectos < 2:
        avisos.append(f"Defectos: {defectos} de 2 puntos iniciales.")
    if clan.get("sangre_debil"):
        m = sum(clase(v) == "merito_debil" for v in propias)
        d = sum(clase(v) == "defecto_debil" for v in propias)
        if not 1 <= m <= 3 or m != d:
            avisos.append("Elige de uno a tres Méritos de Sangre Débil y otros tantos Defectos.")
    return avisos


# ── Reservas de dados ────────────────────────────────────────────

def valor_rasgo(rasgo, hoja, calc):
    """Valor de un rasgo. "a|b" toma el mejor de los dos."""
    if "|" in rasgo:
        return max(valor_rasgo(r, hoja, calc) for r in rasgo.split("|"))
    if rasgo in hoja["atributos"]:
        return hoja["atributos"][rasgo]
    if rasgo in calc["habilidades"]:
        return calc["habilidades"][rasgo]
    return calc["disciplinas"].get(rasgo, {}).get("total", 0)


def _categorias(rasgos):
    cats = set()
    for r in rasgos:
        for parte in r.split("|"):
            info = ATRIBUTOS.get(parte) or HABILIDADES.get(parte)
            if info:
                cats.add(info[1])
    return cats


def reserva(rasgos, hoja, calc, cat, con_poder=False):
    """Desglose de una reserva: rasgos, bono de Sangre, Resonancia e Impedimento."""
    partes = []
    for r in rasgos:
        nombre = " o ".join((ATRIBUTOS.get(p) or HABILIDADES.get(p) or (cat["disciplina"].get(p, {}).get("nombre", p),))[0]
                            for p in r.split("|"))
        partes.append({"nombre": nombre, "valor": valor_rasgo(r, hoja, calc)})
    discs = [d for r in rasgos for d in r.split("|") if d in cat["disciplina"]]
    if (con_poder or discs) and calc["sangre"]["bono"]:
        partes.append({"nombre": "Potencia de Sangre", "valor": calc["sangre"]["bono"]})
    res = hoja["resonancia"]
    if res["intensa"] and res["tipo"] and any(cat["disciplina"][d].get("resonancia") == res["tipo"] for d in discs):
        partes.append({"nombre": "Resonancia", "valor": 1})
    # El Impedimento sigue al primer rasgo, que es el Atributo que manda en la acción
    categorias = _categorias(rasgos[:1])
    if calc["salud"]["impedido"] and "fisico" in categorias and "arrojo_dolor" not in hoja.get("activas", []):
        partes.append({"nombre": "Impedido (Salud)", "valor": -2})
    if calc["voluntad"]["impedido"] and categorias & {"social", "mental"}:
        partes.append({"nombre": "Impedido (Voluntad)", "valor": -2})
    if calc["abrumado"]:
        partes.append({"nombre": "Abrumado por las Máculas", "valor": -2})
    return partes


def total(partes):
    return max(1, sum(p["valor"] for p in partes))
