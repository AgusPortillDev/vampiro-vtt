# Vitae: mesa virtual para Vampiro V5

Tablero compartido, Disciplinas como cartas y Ansia automática, para un Narrador y sus jugadores. Funciona en el navegador, también en el móvil.

- **Interfaz:** React, Tailwind CSS, react-konva (tablero) y dnd-kit (cartas).
- **Servidor:** Django, Django Channels, Redis (salas en vivo) y PostgreSQL (partidas, hojas, mazos, mapas y auditoría).

## Ponerla en marcha

### En un ordenador, con Docker

1. Copia `.env.example` como `.env` y cambia las dos claves.
2. Ejecuta `docker compose up -d --build`.
3. Abre <http://localhost:8000>.

Para que entren otros dispositivos de la misma red, pon en `.env` la IP del ordenador (`HOST_PUBLICO=192.168.1.20`), repite el paso 2 y comparte `http://192.168.1.20:8000`.

### En internet, sin ordenador propio (Render)

1. Sube el contenido de esta carpeta a un repositorio de GitHub, con `render.yaml` en la raíz.
2. En [Render](https://render.com), elige **New > Blueprint** y selecciona el repositorio. `render.yaml` crea el servidor, Redis y PostgreSQL.
3. Abre la dirección `https://….onrender.com` que te dé.

En el plan gratuito, el servidor se duerme tras 15 minutos sin tráfico y tarda alrededor de un minuto en despertar, y **la base de datos caduca a los 30 días** ([condiciones](https://render.com/docs/free)). Para una crónica larga, pasa la base de datos a un plan de pago.

En otro alojamiento sirve el mismo `Dockerfile`. Variables: `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `HOST_PUBLICO` (dominio) y `HTTPS=1`.

## Jugar

1. **Narrador:** crea la partida, sube un mapa en *Mesa* y pulsa *Invitar*.
2. **Jugadores:** abren el enlace, crean cuenta y personaje, y eligen Clan, Depredador y Poderes en *Hoja*.
3. Cada Poder aparece como carta en la mano. Arrástrala al tablero, o sobre una ficha para elegir objetivo. También puedes tocarla y pulsar *Usar*.
4. El servidor tira los controles de Enardecimiento y ajusta el Ansia. En las tiradas, los dados de Ansia sustituyen solos a los normales.
5. *Beber* baja el Ansia. *Sangre* reúne daño, curación, Rubor de la Vida, Compulsiones y Remordimiento.

| | Narrador | Jugador |
|---|---|---|
| Fichas y hojas | Todas | Solo las suyas |
| Mapas, sesión, PNJ, homebrew | Sí | No |
| Tiradas secretas | Ve todas | Puede enviarlas solo al Narrador |
| Auditoría | Toda la partida | Cambios en sus personajes |

## Homebrew

En la pestaña *Homebrew*, el Narrador crea Poderes, Disciplinas, Clanes, tipos de Depredador, Ventajas y Defectos. Los Clanes y Depredadores propios también añaden cosas solos a la hoja. El contenido vale para esa partida.

## Qué calcula y qué no

Calcula reservas, dificultad, críticos, críticos conflictivos y fallos bestiales, controles de Enardecimiento, Ansia, Potencia de Sangre, daño e Impedimento, Frenesí, Compulsiones y Remordimiento.

No aplica solos los efectos narrativos ni los bonos situacionales de cada Poder: la carta los resume e indica la página del manual, y se suman con *Modificador*. La hoja avisa de los repartos iniciales, pero no impide otros.

## Desarrollo

```sh
# Servidor: necesita PostgreSQL y Redis (ver DATABASE_URL y REDIS_URL en config/settings.py)
cd backend && pip install -r requirements.txt
DEBUG=1 python manage.py migrate && DEBUG=1 python manage.py runserver
# Interfaz, en otra terminal: http://localhost:5173
cd frontend && npm install && npm run dev
# Pruebas
cd backend && DEBUG=1 python manage.py test
```

Las reglas están en `backend/juego/reglas/`: `motor.py` (dados), `hoja.py` (hoja), `catalogo.py` y `poderes.py` (datos del manual).
