"""Mecánica pura del manual: dados, Ansia, daño y alimentación.

Nada de aquí toca la base de datos. El azar entra por `rng` para poder probarlo.
"""
import random

from .catalogo import COMPULSIONES, FUENTES, POTENCIA

AZAR = random.SystemRandom()
ANSIA_MAX = 5
RESERVA_MAX = 40


def d10(rng=AZAR):
    return rng.randint(1, 10)


def evaluar(normales, ansia, dificultad):
    """Cuenta éxitos y clasifica la tirada (págs. 120-122 y 205-207)."""
    dados = normales + ansia
    exitos = sum(d >= 6 for d in dados)
    dieces = dados.count(10)
    exitos += (dieces // 2) * 2  # cada par de dieces vale cuatro
    victoria = exitos >= max(dificultad, 1)
    critico = victoria and dieces >= 2
    return {
        "normales": normales, "ansia": ansia, "dificultad": dificultad, "exitos": exitos,
        "victoria": victoria, "margen": exitos - dificultad if victoria else 0,
        "critico": critico, "conflictivo": critico and 10 in ansia,
        "bestial": not victoria and 1 in ansia, "fallo_total": exitos == 0,
    }


def tirar(reserva, ansia=0, dificultad=1, rng=AZAR):
    reserva = min(max(1, reserva), RESERVA_MAX)
    n_ansia = min(ansia, reserva)
    return evaluar([d10(rng) for _ in range(reserva - n_ansia)], [d10(rng) for _ in range(n_ansia)], dificultad)


def repetir(resultado, indices, rng=AZAR):
    """Repite hasta tres dados normales con Fuerza de Voluntad (pág. 122)."""
    indices = set(indices)
    if not 1 <= len(indices) <= 3 or not all(0 <= i < len(resultado["normales"]) for i in indices):
        raise ValueError("Elige entre uno y tres dados normales.")
    normales = [d10(rng) if i in indices else d for i, d in enumerate(resultado["normales"])]
    return evaluar(normales, resultado["ansia"], resultado["dificultad"])


def enardecer(ansia, veces=1, dos_dados=False, rng=AZAR):
    """Controles de Enardecimiento (pág. 211).

    Cada fallo sube el Ansia en 1. Fallar con Ansia 5 no la sube más: cuenta como
    `desbordes`, que piden una prueba de Frenesí de hambre (o causan Letargo).
    """
    controles, desbordes = [], 0
    for _ in range(veces):
        dados = [d10(rng) for _ in range(2 if dos_dados else 1)]
        exito = max(dados) >= 6
        if not exito:
            if ansia >= ANSIA_MAX:
                desbordes += 1
            else:
                ansia += 1
        controles.append({"dados": dados, "exito": exito})
    return {"controles": controles, "ansia": ansia, "desbordes": desbordes}


def aplicar_dano(registro, maximo, cantidad, tipo):
    """Marca daño ya dividido. Lo que no cabe convierte superficial en agravado (pág. 127)."""
    sup, agr = registro["sup"], registro["agr"]
    for _ in range(cantidad):
        if sup + agr < maximo:
            if tipo == "agr":
                agr += 1
            else:
                sup += 1
        elif sup:
            sup, agr = sup - 1, agr + 1
        else:
            break
    return {"sup": sup, "agr": agr}


def mitad_arriba(n):
    return -(-n // 2)


def alimentar(ansia, potencia, fuente_id, cantidad=None, suculencia=False):
    """Ansia resultante tras beber, con las penalizaciones por Potencia (págs. 212 y 216)."""
    fuente = next((f for f in FUENTES if f["id"] == fuente_id), None)
    if fuente is None:
        raise ValueError("Fuente de sangre desconocida.")
    sacia, clase = fuente["sacia"], fuente["clase"]
    if fuente_id in ("humano_grave", "vampiro") and cantidad is not None:
        sacia = min(max(1, cantidad), 4 if fuente_id == "humano_grave" else 5)
    *_, factor, resta, minimo = POTENCIA[potencia]
    if clase in ("animal", "bolsa"):
        if clase == "animal" and suculencia:
            factor = POTENCIA[max(0, potencia - 2)][5]
            sacia += 1
        sacia = int(sacia * factor)
    elif clase == "humano" and fuente_id != "humano_muerte":
        sacia = max(0, sacia - resta)
    if fuente_id == "humano_muerte":
        return 0
    return min(ansia, max(minimo, ansia - sacia))


def compulsion_aleatoria(clan, rng=AZAR):
    """Tabla de la pág. 208. Sin Compulsión de Clan se repite la tirada."""
    while True:
        dado = d10(rng)
        if dado <= 3:
            clave = "ansia"
        elif dado <= 5:
            clave = "supremacia"
        elif dado <= 7:
            clave = "dano"
        elif dado <= 9:
            clave = "paranoia"
        elif clan and clan.get("compulsion"):
            return {"dado": dado, **clan["compulsion"]}
        else:
            continue
        return {"dado": dado, **COMPULSIONES[clave]}
