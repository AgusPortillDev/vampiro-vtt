"""Contenido propio de una partida: se valida y se suma al catálogo del manual."""
import re
import unicodedata

from .catalogo import ATRIBUTOS, HABILIDADES, RESONANCIAS, catalogo_base
from .hoja import ErrorHoja

TIPOS = {"clan": "Clan", "depredador": "Tipo de Depredador", "disciplina": "Disciplina",
         "poder": "Poder", "ventaja": "Ventaja o Defecto"}
DURACIONES = {"pasiva": "Pasiva", "escena": "Una escena", "turno": "Un turno", "noche": "Una noche",
              "instantanea": "Instantánea", "libre": "Hasta que termines"}


def generar_clave(nombre):
    plano = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    return "hb_" + (re.sub(r"[^a-z0-9]+", "_", plano).strip("_")[:40] or "contenido")


def catalogo_partida(contenidos):
    """`contenidos`: iterable de (tipo, clave, datos)."""
    cat = catalogo_base()
    for tipo, clave, datos in contenidos:
        cat[tipo][clave] = {**datos, "id": clave, "homebrew": True}
    return cat


def _txt(d, campo, maximo, obligatorio=False):
    v = d.get(campo) or ""
    if not isinstance(v, str):
        raise ErrorHoja(f"«{campo}» debe ser un texto.")
    v = v.strip()[:maximo]
    if obligatorio and not v:
        raise ErrorHoja(f"Falta «{campo}».")
    return v


def _num(d, campo, minimo, maximo, defecto=0):
    v = d.get(campo, defecto)
    if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= maximo:
        raise ErrorHoja(f"«{campo}» debe estar entre {minimo} y {maximo}.")
    return v


def _ids(valores, conocidos, que):
    if not isinstance(valores, list) or not all(isinstance(v, str) and v in conocidos for v in valores):
        raise ErrorHoja(f"Hay {que} que no existe en esta partida.")
    return list(dict.fromkeys(valores))


def _efectos(lista, cat):
    if not isinstance(lista, list) or len(lista) > 12:
        raise ErrorHoja("Lista de efectos no válida.")
    salida = []
    for e in lista:
        tipo = e.get("tipo") if isinstance(e, dict) else None
        if tipo in ("humanidad", "potencia"):
            salida.append({"tipo": tipo, "valor": _num(e, "valor", -3, 3)})
            continue
        ops = e.get("opciones") if isinstance(e, dict) else None
        if tipo not in ("disciplina", "especialidad", "ventaja", "reparto") or not isinstance(ops, list) or not 1 <= len(ops) <= 8 \
                or not all(isinstance(o, dict) for o in ops):
            raise ErrorHoja("Cada efecto necesita un tipo y al menos una opción.")
        if tipo == "disciplina":
            ids = _ids([o.get("id") for o in ops], cat["disciplina"], "una Disciplina")
            salida.append({"tipo": tipo, "puntos": _num(e, "puntos", 1, 3, 1), "opciones": [{"id": i} for i in ids]})
        elif tipo == "especialidad":
            _ids([o.get("habilidad") for o in ops], HABILIDADES, "una Habilidad")
            salida.append({"tipo": tipo, "opciones": [
                {"habilidad": o["habilidad"], "nombre": _txt(o, "nombre", 60, True)} for o in ops]})
        else:
            _ids([o.get("id") for o in ops], cat["ventaja"], "una Ventaja")
            if tipo == "reparto":
                salida.append({"tipo": tipo, "puntos": _num(e, "puntos", 1, 5), "opciones": [{"id": o["id"]} for o in ops]})
            else:
                salida.append({"tipo": tipo, "opciones": [
                    {"id": o["id"], "puntos": _num(o, "puntos", 0, 6, 1), "nota": _txt(o, "nota", 120)} for o in ops]})
    return salida


def validar(tipo, d, cat):
    """Limpia los datos de un contenido homebrew o lanza ErrorHoja."""
    if tipo not in TIPOS or not isinstance(d, dict):
        raise ErrorHoja("Tipo de contenido desconocido.")
    base = {"nombre": _txt(d, "nombre", 60, True), "resumen": _txt(d, "resumen", 600), "pagina": None}
    if tipo == "disciplina":
        res = d.get("resonancia") or ""
        if res not in ("", *RESONANCIAS):
            raise ErrorHoja("Resonancia desconocida.")
        return {**base, "resonancia": res}
    if tipo == "ventaja":
        if d.get("clase") not in ("merito", "trasfondo", "defecto"):
            raise ErrorHoja("Elige si es Mérito, Trasfondo o Defecto.")
        puntos = d.get("puntos")
        if not isinstance(puntos, list) or not puntos or not all(
                isinstance(p, int) and not isinstance(p, bool) and 1 <= p <= 6 for p in puntos):
            raise ErrorHoja("Indica qué puntuaciones admite, de 1 a 6.")
        return {**base, "clase": d["clase"], "puntos": sorted(set(puntos)), "grupo": "Homebrew"}
    if tipo == "clan":
        comp = d.get("compulsion") if isinstance(d.get("compulsion"), dict) else {}
        nombre = _txt(comp, "nombre", 60)
        return {**base, "apodo": _txt(d, "apodo", 60), "prohibicion": _txt(d, "prohibicion", 400),
                "disciplinas": _ids(d.get("disciplinas") or [], cat["disciplina"], "una Disciplina")[:4],
                "disciplinas_libres": not d.get("disciplinas"),
                "compulsion": {"nombre": nombre, "texto": _txt(comp, "texto", 300)} if nombre else None,
                "efectos": _efectos(d.get("efectos") or [], cat)}
    if tipo == "depredador":
        return {**base, "clanes_vetados": _ids(d.get("clanes_vetados") or [], cat["clan"], "un Clan"),
                "efectos": _efectos(d.get("efectos") or [], cat)}
    # Poder: se convierte en una carta más
    _ids([d.get("disciplina")], cat["disciplina"], "una Disciplina")
    rasgos = {*ATRIBUTOS, *HABILIDADES, *cat["disciplina"]}
    dur = d.get("duracion")
    if dur not in DURACIONES:
        raise ErrorHoja("Elige una duración.")
    coste = _num(d, "coste", 0, 5)
    reserva = _ids(d.get("reserva") or [], rasgos, "un rasgo")[:3]
    contra = _ids(d.get("contra") or [], rasgos, "un rasgo")[:3]
    amalgama = d.get("amalgama") or {}
    if not isinstance(amalgama, dict):
        raise ErrorHoja("Amalgama no válida.")
    _ids(list(amalgama), cat["disciplina"], "una Disciplina")
    return {**base, "tipo": "poder", "disciplina": d["disciplina"], "nivel": _num(d, "nivel", 1, 5, 1),
            "coste": {"min": coste, "max": max(coste, _num(d, "coste_max", 0, 5, coste)), "nota": "",
                      "voluntad_opcional": 0, "maculas": _num(d, "maculas", 0, 5)},
            "reserva": reserva, "contra": contra if reserva else [],
            "dificultad": _num(d, "dificultad", 1, 10, 2) if reserva and not contra else None,
            "duracion": {"tipo": dur, "texto": DURACIONES[dur]},
            "amalgama": {k: _num(amalgama, k, 1, 5) for k in amalgama}, "previo": None}
