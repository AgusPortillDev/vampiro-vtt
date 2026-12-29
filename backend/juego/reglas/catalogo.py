"""Datos de creación de personaje del manual básico: clanes, depredadores y ventajas.

`efectos` describe lo que un Clan o un tipo de Depredador añade a la hoja. El
contenido homebrew usa exactamente el mismo formato:

  {"tipo": "disciplina",   "puntos": 1, "opciones": [{"id": "celeridad"}, ...]}
  {"tipo": "especialidad", "opciones": [{"habilidad": "sigilo", "nombre": "..."}]}
  {"tipo": "ventaja",      "opciones": [{"id": "rebano", "puntos": 1, "nota": ""}]}
  {"tipo": "reparto",      "puntos": 3, "opciones": [{"id": "fama"}, {"id": "rebano"}]}
  {"tipo": "humanidad" | "potencia", "valor": ±1}
"""
from .poderes import PODERES

ATRIBUTOS = {
    "fuerza": ("Fuerza", "fisico"), "destreza": ("Destreza", "fisico"), "resistencia": ("Resistencia", "fisico"),
    "carisma": ("Carisma", "social"), "manipulacion": ("Manipulación", "social"), "compostura": ("Compostura", "social"),
    "inteligencia": ("Inteligencia", "mental"), "astucia": ("Astucia", "mental"), "resolucion": ("Resolución", "mental"),
}

HABILIDADES = {
    "armas_fuego": ("Armas de Fuego", "fisico"), "artesania": ("Artesanía", "fisico"), "atletismo": ("Atletismo", "fisico"),
    "conducir": ("Conducir", "fisico"), "latrocinio": ("Latrocinio", "fisico"), "pelea": ("Pelea", "fisico"),
    "pelea_armas": ("Pelea con Armas", "fisico"), "sigilo": ("Sigilo", "fisico"), "supervivencia": ("Supervivencia", "fisico"),
    "callejeo": ("Callejeo", "social"), "etiqueta": ("Etiqueta", "social"), "interpretacion": ("Interpretación", "social"),
    "intimidacion": ("Intimidación", "social"), "liderazgo": ("Liderazgo", "social"), "perspicacia": ("Perspicacia", "social"),
    "persuasion": ("Persuasión", "social"), "subterfugio": ("Subterfugio", "social"), "trato_animales": ("Trato con Animales", "social"),
    "academicismo": ("Academicismo", "mental"), "ciencias": ("Ciencias", "mental"), "consciencia": ("Consciencia", "mental"),
    "finanzas": ("Finanzas", "mental"), "investigacion": ("Investigación", "mental"), "medicina": ("Medicina", "mental"),
    "ocultismo": ("Ocultismo", "mental"), "politica": ("Política", "mental"), "tecnologia": ("Tecnología", "mental"),
}


def _disc(id, nombre, resonancia, pagina, resumen):
    return {"id": id, "nombre": nombre, "resonancia": resonancia, "pagina": pagina, "resumen": resumen}


DISCIPLINAS = [
    _disc("animalismo", "Animalismo", "animal", 244, "Afinidad con los animales y con la Bestia."),
    _disc("auspex", "Auspex", "flematica", 248, "Percepción extrasensorial y premoniciones."),
    _disc("celeridad", "Celeridad", "colerica", 252, "Velocidad y reflejos sobrenaturales."),
    _disc("dominacion", "Dominación", "flematica", 254, "Control mental a través de la mirada."),
    _disc("fortaleza", "Fortaleza", "melancolica", 258, "Resistencia sobrenatural de cuerpo y mente."),
    _disc("hechiceria", "Hechicería de Sangre", "sanguinea", 271, "Magia que usa la Sangre como vehículo."),
    _disc("ofuscacion", "Ofuscación", "melancolica", 260, "El arte de no ser percibido."),
    _disc("potencia", "Potencia", "colerica", 263, "Fuerza física inhumana."),
    _disc("presencia", "Presencia", "sanguinea", 266, "Atraer, influir y aterrorizar."),
    _disc("protean", "Protean", "animal", 269, "Cambios de forma, de las garras a la niebla."),
    _disc("alquimia", "Alquimia de Sangre Débil", "", 282, "Fórmulas que imitan otras Disciplinas."),
]


def _clan(id, nombre, apodo, disciplinas, pagina, prohibicion, compulsion, efectos=(), **extra):
    return {"id": id, "nombre": nombre, "apodo": apodo, "disciplinas": disciplinas, "pagina": pagina,
            "prohibicion": prohibicion, "compulsion": compulsion, "efectos": list(efectos), **extra}


CLANES = [
    _clan("brujah", "Brujah", "La Chusma", ["celeridad", "potencia", "presencia"], 65,
          "Restas {sev} dados al resistir un Frenesí de furia (mínimo un dado).",
          {"nombre": "Rebelión", "texto": "−2 dados hasta que lleves la contraria o hagas cambiar de opinión a alguien."}),
    _clan("gangrel", "Gangrel", "Los Forasteros", ["animalismo", "fortaleza", "protean"], 69,
          "Tras un Frenesí manifiestas {sev} rasgos animales. Cada uno resta 1 a un Atributo hasta la noche siguiente.",
          {"nombre": "Impulsos animales", "texto": "−3 dados a Manipulación e Inteligencia y frases de una palabra durante una escena."}),
    _clan("malkavian", "Malkavian", "Los Lunáticos", ["auspex", "dominacion", "ofuscacion"], 75,
          "Con un fallo bestial o una Compulsión, −{sev} dados en una categoría de reservas durante la escena.",
          {"nombre": "Delirio", "texto": "−2 dados a Destreza, Manipulación, Compostura y Astucia, y a resistir el terror, durante una escena."}),
    _clan("nosferatu", "Nosferatu", "Las Ratas de Alcantarilla", ["animalismo", "ofuscacion", "potencia"], 81,
          "Eres Repulsivo y no puedes mejorar tu Aspecto. −{sev} dados al hacerte pasar por humano.",
          {"nombre": "Curiosidad malsana", "texto": "−2 dados a todo lo que no sea descubrir un secreto útil."},
          [{"tipo": "ventaja", "opciones": [{"id": "repulsivo", "puntos": 2}]}],
          ventajas_vetadas=["bello", "despampanante"]),
    _clan("toreador", "Toreador", "Los Degenerados", ["auspex", "celeridad", "presencia"], 87,
          "−{sev} dados a las Disciplinas mientras tu entorno no sea hermoso.",
          {"nombre": "Obsesión", "texto": "Algo bello te cautiva: −2 dados a todo lo demás mientras lo percibas."}),
    _clan("tremere", "Tremere", "Los Hechiceros", ["auspex", "dominacion", "hechiceria"], 93,
          "No puedes Vincular a otros Vástagos. A un mortal debes darle de beber {sev} veces más para Vincularlo.",
          {"nombre": "Perfeccionismo", "texto": "−2 dados hasta lograr una victoria crítica. Repetir una acción reduce la penalización."}),
    _clan("ventrue", "Ventrue", "Los Sangre Azul", ["dominacion", "fortaleza", "presencia"], 99,
          "Alimentarte fuera de tu preferencia cuesta {sev} de Fuerza de Voluntad.",
          {"nombre": "Arrogancia", "texto": "−2 dados a lo que no sea liderar, hasta que alguien obedezca una orden tuya."},
          ventajas_vetadas=["garganta_hierro", "vegano"]),
    _clan("caitiff", "Caitiff", "Los sin Clan", [], 105,
          "Sin Prohibición de Clan. Empiezas como Sospechoso y sin Estatus.",
          None, [{"tipo": "ventaja", "opciones": [{"id": "sospechoso", "puntos": 1}]}],
          disciplinas_libres=True, ventajas_vetadas=["estatus"]),
    _clan("sangre_debil", "Sangre Débil", "Los Crepusculares", ["alquimia"], 109,
          "Sin Prohibición de Clan. Sufres daño como un mortal y tu Potencia de Sangre es 0.",
          None, sangre_debil=True, ventajas_vetadas=["mawla", "criados", "estatus"]),
]


def _esp(*opciones):
    return {"tipo": "especialidad", "opciones": [{"habilidad": h, "nombre": n} for h, n in opciones]}


def _d(*ids):
    opciones = [{"id": i, "clanes": ["tremere"]} if i == "hechiceria" else {"id": i} for i in ids]
    return {"tipo": "disciplina", "puntos": 1, "opciones": opciones}


def _v(*opciones):
    return {"tipo": "ventaja", "opciones": [
        {"id": o[0], "puntos": o[1], "nota": o[2] if len(o) > 2 else ""} for o in opciones]}


DEPREDADORES = [
    {"id": "bolsero", "nombre": "Bolsero", "pagina": 175, "clanes_vetados": ["ventrue"],
     "resumen": "Consigues sangre fría en vez de cazar.",
     "efectos": [_esp(("latrocinio", "Forzar Cerraduras"), ("callejeo", "Mercado Negro")), _d("hechiceria", "ofuscacion"),
                 _v(("garganta_hierro", 3)), _v(("enemigo", 2, "Alguien cree que le debes una"))]},
    {"id": "cleaver", "nombre": "Cleaver", "pagina": 176, "resumen": "Bebes en secreto de tu familia y amigos mortales.",
     "efectos": [_esp(("persuasion", "Luz de Gas"), ("subterfugio", "Encubrimiento")), _d("dominacion", "animalismo"),
                 _v(("secreto_oscuro", 2, "Cleaver")), _v(("rebano", 1))]},
    {"id": "consensualista", "nombre": "Consensualista", "pagina": 176, "resumen": "Nunca bebes sin permiso.",
     "efectos": [_esp(("medicina", "Flebotomía"), ("persuasion", "Víctimas")), _d("auspex", "fortaleza"),
                 {"tipo": "humanidad", "valor": 1}, _v(("secreto_oscuro", 1, "Ruptura de la Mascarada")),
                 _v(("exclusion_presa", 1, "Sin consentimiento"))]},
    {"id": "gato_callejero", "nombre": "Gato Callejero", "pagina": 176, "resumen": "Tomas la sangre por la fuerza.",
     "efectos": [_esp(("intimidacion", "Atracos"), ("pelea", "Realizar Presas")), _d("celeridad", "potencia"),
                 {"tipo": "humanidad", "valor": -1}, _v(("contactos", 3, "Criminales"))]},
    {"id": "granjero", "nombre": "Granjero", "pagina": 177, "clanes_vetados": ["ventrue"], "potencia_max": 2,
     "resumen": "Solo te alimentas de animales.",
     "efectos": [_esp(("trato_animales", "Animal específico"), ("supervivencia", "Caza")), _d("animalismo", "protean"),
                 {"tipo": "humanidad", "valor": 1}, _v(("vegano", 2))]},
    {"id": "osiris", "nombre": "Osiris", "pagina": 177, "resumen": "Tus fans o fieles te ofrecen su sangre.",
     "efectos": [_esp(("ocultismo", "Tradición específica"), ("interpretacion", "Campo específico")), _d("hechiceria", "presencia"),
                 {"tipo": "reparto", "puntos": 3, "opciones": [{"id": "fama"}, {"id": "rebano"}]},
                 {"tipo": "reparto", "puntos": 2, "opciones": [{"id": "enemigo"}, {"id": "mitico"}]}]},
    {"id": "reina_ambiente", "nombre": "Reina del Ambiente", "pagina": 177, "resumen": "Una subcultura te adora y te alimenta.",
     "efectos": [_esp(("etiqueta", "Escena específica"), ("liderazgo", "Escena específica"), ("callejeo", "Escena específica")),
                 _d("dominacion", "potencia"), _v(("fama", 1)), _v(("contactos", 1)),
                 _v(("despreciado", 1, "Fuera de tu subcultura"), ("exclusion_presa", 1, "Otra subcultura"))]},
    {"id": "sandman", "nombre": "Sandman", "pagina": 177, "resumen": "Bebes de quienes duermen.",
     "efectos": [_esp(("medicina", "Anestesia"), ("sigilo", "Allanamiento")), _d("auspex", "ofuscacion"), _v(("recursos", 1))]},
    {"id": "sanguijuela", "nombre": "Sanguijuela de la Sangre", "pagina": 178, "resumen": "Bebes de otros vampiros.",
     "efectos": [_esp(("pelea", "Vástagos"), ("sigilo", "Contra Vástagos")), _d("celeridad", "protean"),
                 {"tipo": "humanidad", "valor": -1}, {"tipo": "potencia", "valor": 1},
                 _v(("secreto_oscuro", 2, "Diabolista"), ("rechazado", 2)), _v(("exclusion_presa", 2, "Mortales"))]},
    {"id": "sirena", "nombre": "Sirena", "pagina": 178, "resumen": "Te alimentas mediante la seducción.",
     "efectos": [_esp(("persuasion", "Seducción"), ("subterfugio", "Seducción")), _d("fortaleza", "presencia"),
                 _v(("bello", 2)), _v(("enemigo", 1, "Amante despechado o compañero celoso"))]},
]


def _a(id, clase, nombre, puntos, pagina, resumen, grupo=""):
    return {"id": id, "clase": clase, "nombre": nombre, "puntos": puntos, "pagina": pagina, "resumen": resumen, "grupo": grupo}


R5 = [1, 2, 3, 4, 5]
R3 = [1, 2, 3]

VENTAJAS = [
    # Méritos
    _a("linguistica", "merito", "Lingüística", R5, 179, "Un idioma adicional por punto."),
    _a("bello", "merito", "Bello", [2], 179, "+1 dado a las reservas Sociales en las que cuente tu aspecto.", "Aspecto"),
    _a("despampanante", "merito", "Despampanante", [4], 179, "+2 dados a las reservas Sociales en las que cuente tu aspecto.", "Aspecto"),
    _a("adicto_funcional", "merito", "Adicto Funcional", [1], 180, "+1 dado a una categoría si tu última víctima había consumido tu droga.", "Sustancias"),
    _a("resistencia_vinculo", "merito", "Resistencia al Vínculo", R3, 181, "+1 dado por punto al resistir un Vínculo de Sangre.", "Vínculo"),
    _a("vinculo_breve", "merito", "Vínculo Breve", [2], 181, "Tus Vínculos se debilitan dos niveles al mes.", "Vínculo"),
    _a("invinculable", "merito", "Invinculable", [5], 181, "No puedes ser Vinculado con Sangre.", "Vínculo"),
    _a("sabueso_sangre", "merito", "Sabueso de Sangre", [1], 182, "Hueles la Resonancia con Resolución + Consciencia a dificultad 3.", "Alimentación"),
    _a("garganta_hierro", "merito", "Garganta de Hierro", [3], 182, "Te alimentas de sangre fría, podrida o fraccionada, sin Resonancia.", "Alimentación"),
    _a("comer_comida", "merito", "Comer Comida", [2], 182, "Puedes comer, aunque no te nutre.", "Mítico"),
    # Trasfondos
    _a("aliados", "trasfondo", "Aliados", [1, 2, 3, 4, 5, 6], 184, "Mortales que te ayudan: efectividad más fiabilidad."),
    _a("contactos", "trasfondo", "Contactos", R3, 185, "Gente que te da información en su campo."),
    _a("criados", "trasfondo", "Criados", R3, 186, "Siervos leales que debes mantener bajo control."),
    _a("estatus", "trasfondo", "Estatus", R5, 187, "Tu posición en una Secta de Vástagos."),
    _a("fama", "trasfondo", "Fama", R5, 187, "−1 a la dificultad Social con tus fans por punto."),
    _a("ficha_conocimientos", "trasfondo", "Ficha de Conocimientos", R5, 188, "Conexión con la historia del Mundo de Tinieblas."),
    _a("influencia", "trasfondo", "Influencia", R5, 188, "Poder sobre un grupo o región mortal."),
    _a("mascara", "trasfondo", "Máscara", [1, 2], 189, "Una identidad falsa con papeles."),
    _a("borrado", "trasfondo", "Máscara: Borrado", [1], 189, "Oficialmente no existes. Requiere Máscara 2."),
    _a("curtidor", "trasfondo", "Máscara: Curtidor", [1], 189, "Creas o consigues Máscaras. Requiere Máscara 2."),
    _a("mawla", "trasfondo", "Mawla", R5, 189, "Un Vástago que te guía y te protege."),
    _a("rebano", "trasfondo", "Rebaño", R5, 190, "Sacia tanta Ansia por semana como sus puntos, sin tirar."),
    _a("recursos", "trasfondo", "Recursos", R5, 192, "Ingresos y posesiones."),
    _a("refugio", "trasfondo", "Refugio", R3, 192, "+1 a la dificultad de encontrarte o vigilarte por punto."),
    _a("ref_arsenal", "trasfondo", "Refugio: Arsenal Oculto", R5, 194, "Un puesto de armas por punto.", "Refugio"),
    _a("ref_biblioteca", "trasfondo", "Refugio: Biblioteca", R5, 194, "+1 dado por punto a una Especialidad de estudio.", "Refugio"),
    _a("ref_celda", "trasfondo", "Refugio: Celda", R5, 194, "Retiene a dos prisioneros; escapar es dificultad 5.", "Refugio"),
    _a("ref_laboratorio", "trasfondo", "Refugio: Laboratorio", R5, 194, "+1 dado por punto a Ciencias, Tecnología o Alquimia con Fixatio.", "Refugio"),
    _a("ref_localizacion", "trasfondo", "Refugio: Localización", [1], 194, "+2 dados a Chasse o a la seguridad del Refugio.", "Refugio"),
    _a("ref_lujo", "trasfondo", "Refugio: Lujo", [1], 194, "+2 dados Sociales con invitados mortales.", "Refugio"),
    _a("ref_proteccion", "trasfondo", "Refugio: Protección", R5, 194, "+1 dado por punto contra intrusiones sobrenaturales.", "Refugio"),
    _a("ref_puerta", "trasfondo", "Refugio: Puerta Trasera", R5, 194, "+1 dado por punto para escapar de una vigilancia.", "Refugio"),
    _a("ref_quirofano", "trasfondo", "Refugio: Quirófano", [1], 194, "+2 dados a Medicina en el refugio.", "Refugio"),
    _a("ref_seguridad", "trasfondo", "Refugio: Sistema de Seguridad", R5, 194, "+1 dado por punto para detectar intrusos.", "Refugio"),
    _a("ref_vigilantes", "trasfondo", "Refugio: Vigilantes", R5, 194, "Cuatro guardias y un jefe por punto.", "Refugio"),
    # Defectos
    _a("analfabeto", "defecto", "Analfabeto", [2], 179, "Academicismo y Ciencias quedan limitados a 1."),
    _a("repulsivo", "defecto", "Repulsivo", [2], 179, "−2 dados a las reservas Sociales en las que cuente tu aspecto.", "Aspecto"),
    _a("feo", "defecto", "Feo", [1], 179, "−1 dado a las reservas Sociales en las que cuente tu aspecto.", "Aspecto"),
    _a("caso_perdido", "defecto", "Caso Perdido de Adicción", [2], 179, "−2 dados si tu última víctima no había consumido tu droga.", "Sustancias"),
    _a("adiccion", "defecto", "Adicción", [1], 179, "−1 dado si tu última víctima no había consumido tu droga.", "Sustancias"),
    _a("arcaico", "defecto", "Arcaico", [2], 180, "Tu Tecnología es siempre 0."),
    _a("vivir_pasado", "defecto", "Vivir en el Pasado", [1], 180, "−1 dado Social cuando choquen tus creencias anticuadas."),
    _a("esclavo_vinculado", "defecto", "Esclavo Vinculado", [2], 180, "Un solo trago basta para Vincularte.", "Vínculo"),
    _a("yonqui_vinculo", "defecto", "Yonqui del Vínculo", [1], 180, "−1 dado al actuar contra un Vínculo.", "Vínculo"),
    _a("vinculo_largo", "defecto", "Vínculo Largo", [1], 181, "Tus Vínculos se debilitan un nivel cada tres meses.", "Vínculo"),
    _a("vegano", "defecto", "Vegano", [2], 181, "Beber sangre humana cuesta 2 de Fuerza de Voluntad.", "Alimentación"),
    _a("organovoro", "defecto", "Organóvoro", [2], 181, "Solo te sacian la carne y los órganos humanos.", "Alimentación"),
    _a("sed_matusalen", "defecto", "Sed de Matusalén", [1], 181, "Sin sangre sobrenatural tu Ansia no baja de 1.", "Alimentación"),
    _a("exclusion_presa", "defecto", "Exclusión de Presa", [1, 2], 181, "Beber de cierto tipo de presa te causa Máculas.", "Alimentación"),
    _a("mitico", "defecto", "Defecto Mítico", [1, 2], 182, "Una maldición de leyenda. Anota cuál.", "Mítico"),
    _a("carne_estaca", "defecto", "Carne de Estaca", [2], 182, "Una estaca en el corazón es la Muerte Definitiva.", "Mítico"),
    _a("dano_folclorico", "defecto", "Daño Folclórico", [1], 182, "La plata, el agua bendita o la luz ultravioleta te hieren.", "Mítico"),
    _a("tabu_folclorico", "defecto", "Tabú Folclórico", [1], 182, "Gastas 1 de Voluntad para ignorar tu tabú.", "Mítico"),
    _a("estigmas", "defecto", "Estigmas", [1], 182, "Sangras por manos, pies y frente desde Ansia 4.", "Mítico"),
    _a("enemigo", "defecto", "Enemigo", [1, 2], 184, "Un mortal o grupo que va a por ti."),
    _a("acosadores", "defecto", "Acosadores", [1], 187, "Atraes a personas obsesionadas contigo."),
    _a("rechazado", "defecto", "Rechazado", [2], 187, "Una Secta trabaja activamente contra ti."),
    _a("sospechoso", "defecto", "Sospechoso", [1], 187, "−2 dados Sociales con una Secta."),
    _a("infamia", "defecto", "Infamia", [1, 2, 3], 188, "Eres famoso por algo horrible."),
    _a("secreto_oscuro", "defecto", "Secreto Oscuro", [1, 2], 188, "Una infamia que casi nadie conoce todavía."),
    _a("odiado", "defecto", "Odiado", [2], 189, "Un grupo de la ciudad vive para boicotearte."),
    _a("despreciado", "defecto", "Despreciado", [1], 189, "−1 dado Social con un grupo de la ciudad."),
    _a("cuerpo_neutro", "defecto", "Cuerpo Neutro Conocido", [2], 189, "La Inquisición tiene tus datos."),
    _a("cadaver_conocido", "defecto", "Cadáver Conocido", [1], 189, "La gente sabe que moriste hace poco."),
    _a("adversario", "defecto", "Adversario", R3, 190, "Un Vástago te quiere mal."),
    _a("depredador_manifiesto", "defecto", "Depredador Manifiesto", [2], 190, "−2 dados al cazar. No puedes tener Rebaño."),
    _a("indigente", "defecto", "Indigente", [1], 192, "Ni dinero ni casa."),
    _a("sin_refugio", "defecto", "Sin Refugio", [1], 193, "Debes buscar dónde dormir cada mañana."),
    _a("ref_comprometido", "defecto", "Refugio: Comprometido", [2], 193, "+2 dados para quien quiera entrar o vigilarlo.", "Refugio"),
    _a("ref_espeluznante", "defecto", "Refugio: Espeluznante", [1], 193, "−2 dados Sociales con invitados humanos.", "Refugio"),
    _a("ref_embrujado", "defecto", "Refugio: Embrujado", [1, 2, 3], 194, "Una presencia que no controlas.", "Refugio"),
    # Sangre Débil (sin valor en puntos: un Mérito por cada Defecto)
    *[_a(i, "merito_debil", n, [0], p, r) for i, n, p, r in [
        ("sd_alquimista", "Alquimista de Sangre Débil", 183, "Un punto y una fórmula de Alquimia."),
        ("sd_diurno", "Bebedor Diurno", 183, "El sol te reduce la Salud a la mitad, pero no te quema."),
        ("sd_camaradas", "Camaradas Anarquistas", 183, "Un Mawla Anarquista de 1 punto."),
        ("sd_contacto", "Contacto de la Camarilla", 184, "Un Mawla de la Camarilla de 1 punto que te trata mal."),
        ("sd_disciplina", "Disciplina Afín", 184, "Un punto en una Disciplina a tu elección."),
        ("sd_resiliencia", "Resiliencia Vampírica", 184, "Sufres daño como un vampiro normal."),
        ("sd_vinculante", "Sangre Vinculante", 184, "Puedes crear Vínculos y Abrazar."),
        ("sd_vivido", "Vívido", 184, "Tu corazón late y puedes comer."),
    ]],
    *[_a(i, "defecto_debil", n, [0], p, r) for i, n, p, r in [
        ("sd_carne_muerta", "Carne Muerta", 182, "−1 dado Social cara a cara con mortales."),
        ("sd_dependencia", "Dependencia de Vitae", 182, "Sin Sangre de vampiro semanal pierdes tus Disciplinas."),
        ("sd_dientes", "Dientes de Leche", 183, "No tienes colmillos útiles."),
        ("sd_fragilidad", "Fragilidad Mortal", 183, "No puedes Enardecer la Sangre para curarte."),
        ("sd_maldicion", "Maldición de Clan", 183, "Sufres una Prohibición de Clan con Severidad 1."),
        ("sd_marcado", "Marcado por la Camarilla", 183, "Una marca que no sana te delata."),
        ("sd_rechazado", "Rechazado por los Anarquistas", 183, "Los Anarquistas no te quieren cerca."),
        ("sd_bestial", "Temperamento Bestial", 183, "Haces pruebas de Frenesí como un vampiro normal."),
    ]],
]

# potencia: (arrebato, reparación, bono a Disciplinas, nivel que repite, severidad,
#            sangre animal/envasada, resta por humano, Ansia mínima sin matar)
POTENCIA = {
    0: (0, 1, 0, 0, 0, 1, 0, 1), 1: (1, 1, 0, 1, 1, 1, 0, 1), 2: (1, 2, 1, 1, 1, 0.5, 0, 1),
    3: (2, 2, 1, 2, 2, 0, 0, 1), 4: (2, 3, 2, 2, 2, 0, 1, 1), 5: (3, 3, 2, 3, 3, 0, 1, 2),
    6: (3, 3, 3, 3, 3, 0, 2, 2), 7: (4, 3, 3, 4, 4, 0, 2, 2), 8: (4, 4, 4, 4, 4, 0, 2, 3),
    9: (5, 4, 4, 5, 5, 0, 2, 3), 10: (5, 5, 5, 5, 5, 0, 3, 3),
}

# generación: (potencia mínima, potencia máxima)
GENERACION = {4: (5, 10), 5: (4, 9), 6: (3, 8), 7: (3, 7), 8: (2, 6), 9: (2, 5), 10: (1, 4), 11: (1, 4),
              12: (1, 3), 13: (1, 3), 14: (0, 0), 15: (0, 0), 16: (0, 0)}

FUENTES = [
    {"id": "animales_pequenos", "nombre": "Varios animales pequeños", "sacia": 1, "clase": "animal", "nota": "Una escena"},
    {"id": "animal_mediano", "nombre": "Animal mediano", "sacia": 1, "clase": "animal", "nota": "Un turno"},
    {"id": "animal_grande", "nombre": "Animal grande", "sacia": 2, "clase": "animal", "nota": "Una escena"},
    {"id": "bolsa", "nombre": "Bolsa de sangre", "sacia": 1, "clase": "bolsa", "nota": "Un turno"},
    {"id": "humano_sorbo", "nombre": "Sorbo a un humano", "sacia": 1, "clase": "humano", "nota": "Tres turnos"},
    {"id": "humano", "nombre": "Beber sin dañar", "sacia": 2, "clase": "humano", "nota": "Una escena"},
    {"id": "humano_grave", "nombre": "Beber hasta dañar", "sacia": 4, "clase": "humano", "nota": "Riesgo de muerte"},
    {"id": "humano_muerte", "nombre": "Vaciar y matar", "sacia": 5, "clase": "humano", "nota": "Única forma de llegar a 0"},
    {"id": "vampiro", "nombre": "Sangre de vampiro", "sacia": 1, "clase": "vampiro", "nota": "Riesgo de Vínculo"},
]

COMPULSIONES = {
    "ansia": {"nombre": "Ansia", "texto": "−2 dados a todo lo que no lleve a alimentarte. Acaba al saciar 1 de Ansia."},
    "supremacia": {"nombre": "Supremacía", "texto": "−2 dados a lo que no sea imponerte. Acaba al ganar y regodearte."},
    "dano": {"nombre": "Daño", "texto": "−2 dados a lo que no cause daño. Acaba al incapacitar, destruir o ahuyentar algo."},
    "paranoia": {"nombre": "Paranoia", "texto": "−2 dados a lo que no sea ponerte a salvo. Acaba tras una hora en lugar seguro."},
}

RESONANCIAS = {"colerica": "Colérica", "melancolica": "Melancólica", "flematica": "Flemática",
               "sanguinea": "Sanguínea", "animal": "Animal"}


def catalogo_base():
    """Catálogo del manual, indexado por id. Devuelve copias independientes."""
    import copy
    return copy.deepcopy({
        "clan": {c["id"]: c for c in CLANES},
        "depredador": {d["id"]: d for d in DEPREDADORES},
        "disciplina": {d["id"]: d for d in DISCIPLINAS},
        "poder": {p["id"]: p for p in PODERES},
        "ventaja": {v["id"]: v for v in VENTAJAS},
    })


def catalogo_publico(catalogo):
    """Lo que necesita el navegador para pintar la hoja y las cartas."""
    return {
        **catalogo,
        "atributos": {k: {"nombre": n, "categoria": c} for k, (n, c) in ATRIBUTOS.items()},
        "habilidades": {k: {"nombre": n, "categoria": c} for k, (n, c) in HABILIDADES.items()},
        "fuentes": FUENTES, "resonancias": RESONANCIAS, "compulsiones": COMPULSIONES,
    }
