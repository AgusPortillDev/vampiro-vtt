from django.test import SimpleTestCase

from juego.reglas import hoja as H
from juego.reglas import homebrew as HB
from juego.reglas import motor
from juego.reglas.catalogo import (ATRIBUTOS, CLANES, DEPREDADORES, HABILIDADES, catalogo_base)


class Dados:
    """Azar amañado: devuelve los valores dados, en orden."""

    def __init__(self, *valores):
        self.v = list(valores)

    def randint(self, _a, _b):
        return self.v.pop(0)


CAT = catalogo_base()


def hoja(**cambios):
    h = H.hoja_nueva()
    for ruta, valor in cambios.items():
        h, *_ = H.editar(h, ruta.replace("__", "."), valor, CAT)
    return h


class Catalogo(SimpleTestCase):
    def test_todas_las_referencias_existen(self):
        rasgos = {*ATRIBUTOS, *HABILIDADES, *CAT["disciplina"]}
        for p in CAT["poder"].values():
            self.assertIn(p["disciplina"], CAT["disciplina"])
            for r in p["reserva"] + p["contra"]:
                self.assertTrue(set(r.split("|")) <= rasgos, p["id"])
            self.assertTrue(set(p["amalgama"]) <= set(CAT["disciplina"]))
            self.assertTrue(p["previo"] is None or p["previo"] in CAT["poder"])
            self.assertTrue(not p["reserva"] or p["contra"] or p["dificultad"] or p["id"] == "premonicion", p["id"])
        for x in CLANES + DEPREDADORES:
            for ef in x["efectos"]:
                for o in ef.get("opciones", []):
                    destino = {"disciplina": "disciplina", "ventaja": "ventaja", "reparto": "ventaja"}.get(ef["tipo"])
                    if destino:
                        self.assertIn(o["id"], CAT[destino])
                        if "puntos" in o:
                            self.assertIn(o["puntos"], CAT["ventaja"][o["id"]]["puntos"], (x["id"], o))
                    else:
                        self.assertIn(o["habilidad"], HABILIDADES)


class Tiradas(SimpleTestCase):
    def test_ejemplos_del_manual(self):
        # Freja, pág. 121: tres dieces y dos fallos son 5 éxitos
        self.assertEqual(motor.evaluar([10, 10, 10, 2, 3], [], 3)["exitos"], 5)
        self.assertEqual(motor.evaluar([10] * 4, [], 3)["exitos"], 8)

    def test_critico_conflictivo_y_fallo_bestial(self):
        self.assertTrue(motor.evaluar([10, 2], [10], 3)["conflictivo"])
        self.assertFalse(motor.evaluar([10, 10], [7], 3)["conflictivo"])
        self.assertTrue(motor.evaluar([7], [1], 3)["bestial"])
        self.assertFalse(motor.evaluar([7, 7, 7], [1], 3)["bestial"], "si vence no hay fallo bestial")
        self.assertFalse(motor.evaluar([1], [2], 3)["bestial"], "el 1 debe salir en un dado de Ansia")

    def test_los_dados_de_ansia_sustituyen_a_los_normales(self):
        r = motor.tirar(3, ansia=5)
        self.assertEqual((len(r["normales"]), len(r["ansia"])), (0, 3))

    def test_repetir_solo_dados_normales(self):
        r = motor.evaluar([2, 3, 8], [1], 3)
        nueva = motor.repetir(r, [0, 1], Dados(9, 10))
        self.assertEqual((nueva["normales"], nueva["ansia"], nueva["victoria"]), ([9, 10, 8], [1], True))
        for malos in ([], [0, 1, 2, 0, 3], [5]):
            with self.assertRaises(ValueError):
                motor.repetir(r, malos)


class Ansia(SimpleTestCase):
    def test_controles(self):
        self.assertEqual(motor.enardecer(2, 1, rng=Dados(6))["ansia"], 2)
        self.assertEqual(motor.enardecer(2, 2, rng=Dados(5, 1))["ansia"], 4)

    def test_la_potencia_deja_tirar_dos_dados(self):
        r = motor.enardecer(2, 1, dos_dados=True, rng=Dados(2, 9))
        self.assertEqual((r["ansia"], r["controles"][0]["exito"]), (2, True))

    def test_desborde_con_ansia_cinco(self):
        r = motor.enardecer(4, 2, rng=Dados(1, 1))
        self.assertEqual((r["ansia"], r["desbordes"]), (5, 1))

    def test_alimentarse_segun_potencia(self):
        casos = [  # ansia, potencia, fuente, cantidad → resultado
            (4, 1, "humano", None, 2), (2, 1, "humano", None, 1), (4, 1, "humano_muerte", None, 0),
            (4, 1, "animal_mediano", None, 3), (4, 2, "animal_mediano", None, 4), (4, 2, "animal_grande", None, 3),
            (4, 3, "bolsa", None, 4), (5, 4, "humano", None, 4), (3, 5, "humano_grave", 4, 2), (5, 1, "humano_grave", 3, 2),
            (1, 5, "humano", None, 1),
        ]
        for ansia, potencia, fuente, cantidad, espera in casos:
            self.assertEqual(motor.alimentar(ansia, potencia, fuente, cantidad), espera, (ansia, potencia, fuente))


class Dano(SimpleTestCase):
    def test_el_exceso_convierte_superficial_en_agravado(self):
        self.assertEqual(motor.aplicar_dano({"sup": 0, "agr": 0}, 5, 3, "sup"), {"sup": 3, "agr": 0})
        self.assertEqual(motor.aplicar_dano({"sup": 4, "agr": 0}, 5, 3, "sup"), {"sup": 3, "agr": 2})
        self.assertEqual(motor.aplicar_dano({"sup": 0, "agr": 5}, 5, 2, "agr"), {"sup": 0, "agr": 5})


class Hoja(SimpleTestCase):
    def test_depredador_se_aplica_y_se_retira_solo(self):
        h = hoja(clan="toreador", depredador="sirena")
        h, *_ = H.editar(h, "elecciones", {"depredador": {"0": 1, "1": 1}, "principal": "auspex", "secundaria": "presencia"}, CAT)
        c = H.calcular(h, CAT)
        self.assertEqual(c["disciplinas"]["presencia"]["total"], 2)
        self.assertEqual({v["id"] for v in c["ventajas"]}, {"bello", "enemigo"})
        self.assertEqual(c["habilidades"]["subterfugio"], 1, "la Especialidad regala el primer punto")
        self.assertEqual(c["pendientes"], [])
        h, *_ = H.editar(h, "depredador", "granjero", CAT)
        c = H.calcular(h, CAT)
        self.assertEqual({v["id"] for v in c["ventajas"]}, {"vegano"})
        self.assertEqual((c["humanidad"], c["habilidades"]["subterfugio"]), (8, 0))
        self.assertEqual(len(c["pendientes"]), 2)

    def test_sanguijuela_y_osiris(self):
        c = H.calcular(hoja(clan="brujah", depredador="sanguijuela"), CAT)
        self.assertEqual((c["humanidad"], c["potencia"]), (6, 2))
        h = hoja(clan="brujah", depredador="osiris", elecciones={"depredador": {"2": {"fama": 2, "rebano": 5}}})
        self.assertEqual({v["id"]: v["puntos"] for v in H.calcular(h, CAT)["ventajas"]}, {"fama": 2, "rebano": 1})

    def test_restricciones_de_clan(self):
        for clan, dep in (("ventrue", "granjero"), ("ventrue", "bolsero"), ("sangre_debil", "sirena")):
            with self.assertRaises(H.ErrorHoja):
                hoja(clan=clan, depredador=dep)
        # La Hechicería del Bolsero es solo para Tremere
        for clan, espera in (("tremere", 1), ("brujah", 0)):
            h = hoja(clan=clan, depredador="bolsero", elecciones={"depredador": {"1": 0}})
            self.assertEqual(H.calcular(h, CAT)["disciplinas"].get("hechiceria", {}).get("total", 0), espera, clan)
        self.assertEqual(hoja(depredador="granjero", clan="ventrue")["depredador"], "")

    def test_nosferatu_caitiff_y_sangre_debil(self):
        self.assertEqual(H.calcular(hoja(clan="nosferatu"), CAT)["ventajas"][0]["id"], "repulsivo")
        with self.assertRaises(H.ErrorHoja):
            hoja(clan="nosferatu", ventajas=[{"id": "bello", "puntos": 2}])
        self.assertEqual(H.calcular(hoja(clan="caitiff"), CAT)["ventajas"][0]["id"], "sospechoso")
        h = hoja(clan="sangre_debil")
        self.assertEqual((h["generacion"], H.calcular(h, CAT)["potencia"]), (14, 0))

    def test_poderes_exigen_nivel_amalgama_y_puntos_libres(self):
        base = dict(clan="nosferatu", elecciones={"principal": "ofuscacion", "secundaria": "animalismo"})
        h = hoja(**base, poderes=["capa_sombras", "paso_invisible"])
        for malo in (["fantasma_maquina"], ["capa_sombras", "paso_invisible", "silencio_muerte"], ["colmena"], ["bravura"]):
            with self.assertRaises(H.ErrorHoja):
                H.editar(h, "poderes", malo, CAT)
        h, *_ = H.editar(h, "disciplinas.animalismo", 2, CAT)
        h, *_ = H.editar(h, "poderes", ["capa_sombras", "paso_invisible", "colmena"], CAT)
        h, *_ = H.editar(h, "elecciones", {"principal": "animalismo", "secundaria": "ofuscacion"}, CAT)
        self.assertEqual(set(H.calcular(h, CAT)["bloqueados"]), {"paso_invisible", "colmena"})

    def test_resiliencia_suma_salud_y_no_deja_dano_colgando(self):
        h = hoja(clan="gangrel", elecciones={"principal": "fortaleza", "secundaria": "protean"}, poderes=["resiliencia"])
        self.assertEqual(H.calcular(h, CAT)["salud"]["max"], 7)
        h, *_ = H.editar(h, "salud", {"sup": 5, "agr": 2}, CAT)
        h, *_ = H.editar(h, "poderes", [], CAT)
        self.assertEqual(h["salud"], {"sup": 3, "agr": 2})

    def test_reserva_con_potencia_resonancia_e_impedimento(self):
        h = hoja(clan="ventrue", potencia=2, elecciones={"principal": "dominacion", "secundaria": "presencia"},
                 resonancia={"tipo": "flematica", "intensa": True}, voluntad={"sup": 4, "agr": 0})
        p = H.reserva(["carisma", "dominacion"], h, H.calcular(h, CAT), CAT)
        self.assertEqual([x["valor"] for x in p], [2, 2, 1, 1, -2])

    def test_no_se_puede_editar_lo_que_no_existe(self):
        for ruta, valor in (("tipo", "mortal"), ("atributos.fuerza", 9), ("atributos.magia", 2), ("ansia", True),
                            ("frenesi", {"x": 1}), ("ventajas", [{"id": "bello", "puntos": 5}]), ("notas", 3), ("generacion", 15)):
            with self.assertRaises(H.ErrorHoja, msg=ruta):
                H.editar(hoja(clan="brujah"), ruta, valor, CAT)


class Homebrew(SimpleTestCase):
    def test_un_clan_propio_funciona_como_los_del_manual(self):
        disc = HB.validar("disciplina", {"nombre": "Vicisitud", "resonancia": "sanguinea"}, CAT)
        cat = HB.catalogo_partida([("disciplina", "hb_vicisitud", disc)])
        clan = HB.validar("clan", {"nombre": "Tzimisce", "disciplinas": ["animalismo", "auspex", "hb_vicisitud"],
                                   "prohibicion": "Pierdes {sev} dados lejos de tu tierra.",
                                   "efectos": [{"tipo": "ventaja", "opciones": [{"id": "refugio", "puntos": 1}]}]}, cat)
        poder = HB.validar("poder", {"nombre": "Moldear", "disciplina": "hb_vicisitud", "nivel": 2, "coste": 1,
                                     "reserva": ["destreza", "hb_vicisitud"], "dificultad": 3, "duracion": "escena"}, cat)
        cat = HB.catalogo_partida([("disciplina", "hb_vicisitud", disc), ("clan", "hb_t", clan), ("poder", "hb_moldear", poder)])
        h = H.hoja_nueva()
        for ruta, v in (("clan", "hb_t"), ("elecciones", {"principal": "hb_vicisitud", "secundaria": "auspex"}), ("poderes", ["hb_moldear"])):
            h, *_ = H.editar(h, ruta, v, cat)
        c = H.calcular(h, cat)
        self.assertEqual((c["bloqueados"], c["ventajas"][0]["id"]), ({}, "refugio"))
        self.assertEqual(c["prohibicion"], "Pierdes 1 dado lejos de tu tierra.")

    def test_rechaza_referencias_inventadas(self):
        for tipo, d in (("poder", {"nombre": "x", "disciplina": "nada"}), ("clan", {"nombre": "x", "disciplinas": ["nada"]}),
                        ("depredador", {"nombre": "x", "efectos": [{"tipo": "raro"}]}), ("ventaja", {"nombre": "x", "clase": "merito", "puntos": [9]}),
                        ("disciplina", {"nombre": ""}), ("otro", {"nombre": "x"})):
            with self.assertRaises(H.ErrorHoja):
                HB.validar(tipo, d, CAT)
