import { DndContext, DragOverlay, MouseSensor, TouchSensor, pointerWithin, useDroppable, useSensor, useSensors } from '@dnd-kit/core'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import Auditoria from '../componentes/Auditoria.jsx'
import { Carta } from '../componentes/Carta.jsx'
import { UsarCarta } from '../componentes/dialogos.jsx'
import Dock from '../componentes/Dock.jsx'
import Hoja from '../componentes/Hoja.jsx'
import Homebrew from '../componentes/Homebrew.jsx'
import PanelMesa, { FichaElegida } from '../componentes/PanelMesa.jsx'
import Registro, { Evento } from '../componentes/Registro.jsx'
import Tablero from '../componentes/Tablero.jsx'
import { MesaCtx } from '../componentes/ui.jsx'
import { useSala } from '../sala.js'

const PESTANAS = [['hoja', 'Hoja'], ['registro', 'Registro'], ['mesa', 'Mesa'], ['homebrew', 'Homebrew'], ['auditoria', 'Auditoría']]

function useAncho() {
  const q = useMemo(() => matchMedia('(min-width: 1024px)'), [])
  const [ancho, setAncho] = useState(q.matches)
  useEffect(() => { const f = () => setAncho(q.matches); q.addEventListener('change', f); return () => q.removeEventListener('change', f) }, [q])
  return ancho
}

function ZonaTablero({ children, arrastrando }) {
  const { setNodeRef, isOver } = useDroppable({ id: 'tablero' })
  return (
    <div ref={setNodeRef} className="relative min-h-0 min-w-0 flex-1">
      {children}
      {arrastrando && <div className={`pointer-events-none absolute inset-2 grid place-items-start justify-center rounded-lg border-2 border-dashed pt-4 ${isOver ? 'border-sangre-2 bg-sangre/15' : 'border-niebla/60'}`}><span className="rounded-md bg-noche px-3 py-1.5 font-bold">{isOver ? 'Suelta para usarla' : 'Arrastra al tablero para usarla'}</span></div>}
    </div>)
}

export default function Mesa({ id, ir }) {
  const sala = useSala(id)
  const { estado, conexion } = sala
  const [error, setError] = useState('')
  const [pjId, setPjId] = useState(null)
  const [pestana, setPestana] = useState(null)
  const [carta, setCarta] = useState(null) // {poder, ficha}
  const [activa, setActiva] = useState(null)
  const [fichaId, setFichaId] = useState(null)
  const [resultado, setResultado] = useState(null)
  const tablero = useRef(null)
  const ancho = useAncho()
  const sensores = useSensors(useSensor(MouseSensor, { activationConstraint: { distance: 6 } }), useSensor(TouchSensor, { activationConstraint: { delay: 160, tolerance: 8 } }))

  const hacer = useCallback((accion, datos) => sala.hacer(accion, datos).catch((e) => { setError(e.message); throw e }), [sala.hacer])
  useEffect(() => {
    if (!error) return
    const t = setTimeout(() => setError(''), 6000)
    return () => clearTimeout(t)
  }, [error])

  const ultimo = estado?.ultimo
  useEffect(() => { if (ultimo && !['sistema', 'chat'].includes(ultimo.tipo)) setResultado(ultimo) }, [ultimo])
  useEffect(() => {
    if (!resultado) return
    const t = setTimeout(() => setResultado(null), 9000)
    return () => clearTimeout(t)
  }, [resultado])

  const mios = estado?.personajes.filter((p) => p.completo) || []
  const pj = mios.find((p) => p.id === pjId) || mios.find((p) => p.dueno === estado.yo.id) || mios[0]
  const visible = pestana || (ancho ? (estado?.yo.rol === 'gm' || !pj ? 'mesa' : 'hoja') : pj || estado?.yo.rol === 'gm' ? 'tablero' : 'mesa')

  if (conexion === 'expulsado') return <div className="grid h-full place-items-center p-6 text-center"><div><p className="mb-4 text-xl">No formas parte de esta partida.</p><button className="boton-sangre" onClick={() => ir('/')}>Ver mis partidas</button></div></div>
  if (!estado) return <p className="p-8 text-center text-niebla">{conexion === 'perdida' ? 'No se puede conectar con la mesa. Reintentando…' : 'Entrando en la mesa…'}</p>

  const gm = estado.yo.rol === 'gm'
  const elegirPj = (n) => { setPjId(n); setPestana('hoja'); setFichaId(null) }
  const abrirCarta = (poder, ficha = null) => setCarta({ poder, ficha })
  const ponerFicha = (d) => {
    // En el móvil el tablero no está a la vista: se coloca en el centro del mapa
    const m = estado.tablero.mapas.find((x) => x.id === estado.tablero.activo)
    const p = tablero.current?.centro() || { x: m.ancho / 2, y: m.alto / 2 }
    // Busca la casilla libre más cercana para no tapar otras fichas
    const pasos = [-3, -2, -1, 0, 1, 2, 3]
    const huecos = pasos.flatMap((i) => pasos.map((j) => ({ x: p.x + i * m.casilla, y: p.y + j * m.casilla, d: Math.hypot(i, j) })))
      .filter((h) => h.x >= 0 && h.y >= 0 && h.x <= m.ancho && h.y <= m.alto).sort((a, b) => a.d - b.d)
    const libre = huecos.find((h) => estado.tablero.fichas.every((f) => Math.hypot(f.x - h.x, f.y - h.y) >= m.casilla * 0.95)) || p
    hacer('ficha.crear', { ...d, x: libre.x, y: libre.y }).then(() => !ancho && setPestana('tablero'), () => {})
  }

  const soltar = ({ active, over, activatorEvent, delta }) => {
    setActiva(null)
    if (!over || !pj) return
    const poder = estado.catalogo.poder[active.data.current.carta]
    if (over.id === 'mazo') return void hacer('carta.mover', { personaje: pj.id, carta: poder.id, zona: 'reserva' }).catch(() => {})
    if (over.id !== 'tablero') return
    const o = activatorEvent.touches?.[0] || activatorEvent
    const ficha = tablero.current?.fichaEn(o.clientX + delta.x, o.clientY + delta.y, pj.id)
    const decide = poder.reserva.length > 0 || poder.coste.max !== poder.coste.min || poder.coste.voluntad_opcional > 0
    if (decide || (pj.datos.ansia >= 5 && poder.coste.min > 0)) abrirCarta(poder, ficha)
    else hacer('carta.usar', { personaje: pj.id, carta: poder.id, coste: poder.coste.min, ficha: ficha?.id ?? null }).catch(() => {})
  }

  const ficha = estado.tablero.fichas.find((f) => f.id === fichaId)
  const paneles = {
    hoja: <Hoja key={pj?.id} pj={pj} abrirCarta={abrirCarta} />, registro: <Registro />, auditoria: <Auditoria />, homebrew: <Homebrew />,
    mesa: <PanelMesa alElegirPj={elegirPj} ponerFicha={ponerFicha} ir={ir} />,
  }
  const enTablero = ancho || visible === 'tablero'
  const pestanas = ancho ? PESTANAS : [['tablero', 'Tablero'], ...PESTANAS]

  return (
    <MesaCtx value={{ ...estado, gm, hacer, arrastrar: sala.arrastrar }}>
      <DndContext sensors={sensores} collisionDetection={pointerWithin} autoScroll={false} onDragStart={({ active }) => { setActiva(estado.catalogo.poder[active.data.current.carta]); navigator.vibrate?.(12) }} onDragEnd={soltar} onDragCancel={() => setActiva(null)}>
        <div className="flex h-dvh flex-col lg:grid lg:grid-cols-[minmax(0,1fr)_400px] lg:grid-rows-1">
          {enTablero && <main className="flex min-h-0 min-w-0 flex-1 flex-col">
            <ZonaTablero arrastrando={activa}>
              <Tablero ref={tablero} elegida={fichaId} alElegir={setFichaId} />
              {ficha && <FichaElegida ficha={ficha} alElegirPj={elegirPj} alCerrar={() => setFichaId(null)} />}
              {!estado.partida.abierta && !ficha && <p className="absolute top-3 left-3 max-w-[calc(100%-1.5rem)] rounded-md bg-noche-3/95 px-3 py-2">{gm ? 'Sesión cerrada. ' : 'El Narrador aún no ha abierto la sesión.'}{gm && <button className="font-bold underline underline-offset-4" onClick={() => hacer('sesion.abrir').catch(() => {})}>Abrirla</button>}</p>}
            </ZonaTablero>
            <Dock pj={pj} mios={mios} alCambiarPj={setPjId} abrirCarta={abrirCarta} />
          </main>}
          {(ancho || !enTablero) && <aside className="papel flex min-h-0 flex-1 flex-col">
            {ancho && <nav className="flex border-b border-hueso-3 bg-hueso-2" aria-label="Paneles">{pestanas.map(([k, n]) => <button key={k} aria-current={visible === k ? 'page' : undefined} onClick={() => setPestana(k)} className={`min-h-12 flex-1 px-1 font-bold ${visible === k ? 'bg-hueso text-sangre' : 'text-tinta-2 hover:text-tinta'}`}>{n}</button>)}</nav>}
            <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain">{paneles[visible]}</div>
          </aside>}
          {!ancho && <nav className="sin-barra flex shrink-0 overflow-x-auto bg-noche pb-[env(safe-area-inset-bottom)]" aria-label="Secciones">{pestanas.map(([k, n]) => <button key={k} aria-current={visible === k ? 'page' : undefined} onClick={() => setPestana(k)} className={`min-h-13 shrink-0 grow px-2 text-[15px] font-bold ${visible === k ? 'border-t-2 border-sangre-2 text-hueso' : 'border-t-2 border-transparent text-niebla'}`}>{n}</button>)}</nav>}
        </div>

        {resultado && visible !== 'registro' && <div className={`papel fixed top-3 z-30 max-h-[70dvh] overflow-y-auto rounded-lg p-4 pr-11 shadow-2xl ${ancho ? 'left-3 w-[370px]' : 'inset-x-3'}`} role="status">
          <button className="absolute top-1 right-1 grid size-10 place-items-center text-2xl" aria-label="Cerrar resultado" onClick={() => setResultado(null)}>×</button>
          <Evento key={resultado.id} e={estado.eventos.find((e) => e.id === resultado.id) || resultado} /></div>}
        {conexion === 'perdida' && <p role="status" className="fixed inset-x-0 top-0 z-40 bg-[#7a4a10] p-2 text-center font-bold text-white">Se perdió la conexión. Reconectando…</p>}
        {carta && pj && <UsarCarta {...carta} pj={pj} alCerrar={() => setCarta(null)} />}
        {error && <div popover="manual" ref={(n) => n && !n.matches(':popover-open') && n.showPopover()} role="alert" className="fixed inset-x-3 top-auto bottom-6 mx-auto w-fit max-w-md rounded-md border-2 border-sangre-2 bg-noche px-4 py-3 font-bold text-hueso shadow-2xl">{error}</div>}
        <DragOverlay dropAnimation={null}>{activa && <div className="rotate-3"><Carta poder={activa} /></div>}</DragOverlay>
      </DndContext>
    </MesaCtx>
  )
}
