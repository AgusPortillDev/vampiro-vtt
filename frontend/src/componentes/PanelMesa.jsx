import { useState } from 'react'
import { api } from '../api.js'
import { Borrar, Paso, Texto, useMesa } from './ui.jsx'

const COLORES = ['#a3203a', '#2f5d8c', '#3b7d4f', '#8a5a1e', '#6d4aa0', '#17706e', '#a03b78', '#59606c']
const Bloque = ({ titulo, children }) => <section className="border-t border-hueso-3 py-4 first:border-0 first:pt-0"><h3 className="mb-2 text-lg font-extrabold">{titulo}</h3>{children}</section>

export function CrearPersonaje({ alCrear, inicial }) {
  const { hacer, gm, personajes } = useMesa()
  const [nombre, setNombre] = useState('')
  const [tipo, setTipo] = useState('vampiro')
  const crear = (e) => {
    e.preventDefault()
    hacer('personaje.crear', { nombre, tipo, color: COLORES[personajes.length % COLORES.length] }).then((r) => { setNombre(''); alCrear(r.id) }, () => {})
  }
  return (
    <form className="flex flex-wrap gap-2" onSubmit={crear}>
      <input className="campo w-auto min-w-0 flex-1 basis-40" required maxLength={80} aria-label="Nombre del personaje" placeholder={gm ? 'Nombre del PNJ' : 'Nombre de tu vampiro'} value={nombre} onChange={(e) => setNombre(e.target.value)} autoFocus={inicial} />
      {gm && <select aria-label="Tipo" className="campo w-auto" value={tipo} onChange={(e) => setTipo(e.target.value)}><option value="vampiro">Vampiro</option><option value="mortal">Mortal</option></select>}
      <button className="boton-sangre">Crear</button>
    </form>)
}

export default function PanelMesa({ alElegirPj, ponerFicha, ir }) {
  const { partida, yo, gm, hacer, personajes, presentes, tablero } = useMesa()
  const [aviso, setAviso] = useState('')
  const [subiendo, setSubiendo] = useState(false)
  const intenta = (a, d) => hacer(a, d).catch(() => {})
  const mapa = tablero.mapas.find((m) => m.id === tablero.activo)
  const enlace = `${location.origin}/unirse/${partida.codigo}`
  const invitar = async () => {
    try {
      if (navigator.share) await navigator.share({ title: partida.nombre, text: `Únete a mi partida de Vampiro: ${partida.nombre}`, url: enlace })
      else { await navigator.clipboard.writeText(enlace); setAviso('Enlace copiado.') }
    } catch (e) { if (e.name !== 'AbortError') setAviso('No se pudo copiar. Mantén pulsado el enlace para copiarlo.') }
  }
  const subir = async (e) => {
    const f = e.target.files[0]
    e.target.value = ''
    if (!f) return
    const fd = new FormData()
    fd.append('imagen', f)
    fd.append('nombre', f.name.replace(/\.\w+$/, '').slice(0, 80))
    setSubiendo(true); setAviso('')
    try { await api(`partidas/${partida.id}/mapas`, fd) } catch (x) { setAviso(x.message) }
    setSubiendo(false)
  }
  const nombreDe = (id) => partida.miembros.find((m) => m.id === id)?.nombre

  return (
    <div className="px-4 py-4">
      <Bloque titulo={partida.nombre}>
        <p>{partida.abierta ? 'La sesión está abierta.' : gm ? 'La sesión está cerrada: los jugadores pueden preparar su hoja, pero no tirar ni mover fichas.' : 'La sesión está cerrada. Puedes preparar tu hoja mientras el Narrador la abre.'}</p>
        {gm && <div className="mt-2 flex flex-wrap gap-2">
          <button className={partida.abierta ? 'boton-papel' : 'boton-sangre'} onClick={() => intenta(partida.abierta ? 'sesion.cerrar' : 'sesion.abrir')}>{partida.abierta ? 'Cerrar sesión de juego' : 'Abrir sesión de juego'}</button>
          {partida.abierta && <button className="boton-papel" title="Los Poderes de escena vuelven a la mano" onClick={() => intenta('escena.terminar')}>Terminar escena</button>}</div>}
        {gm ? <div className="mt-3"><span className="etiqueta">Principios de la Crónica</span><Texto area aria-label="Principios de la Crónica" valor={partida.principios} maxLength={2000} alGuardar={(v) => intenta('partida.editar', { nombre: partida.nombre, principios: v })} /></div>
          : partida.principios && <p className="mt-2 whitespace-pre-wrap"><strong>Principios de la Crónica:</strong> {partida.principios}</p>}
      </Bloque>

      <Bloque titulo="Jugadores">
        {gm && <div className="mb-3 rounded-md bg-hueso-2 p-3"><p>Código: <strong className="text-xl tracking-wider select-all">{partida.codigo}</strong></p><p className="mb-2 text-sm break-all text-tinta-2 select-all">{enlace}</p><button className="boton-sangre" onClick={invitar}>Invitar</button></div>}
        {aviso && <p role="status" className="mb-2 font-bold">{aviso}</p>}
        <ul>{partida.miembros.map((m) => (
          <li key={m.id} className="flex min-h-11 items-center justify-between gap-2"><span><strong>{m.nombre}</strong> <span className="text-tinta-2">{m.rol === 'gm' ? 'Narrador' : 'Jugador'}{m.id === yo.id && ', tú'}, {presentes.includes(m.id) ? 'en la mesa' : 'sin conectar'}</span></span>
            {gm && m.rol !== 'gm' && <Borrar texto="Expulsar" alConfirmar={() => intenta('miembro.expulsar', { usuario: m.id })} />}</li>))}</ul>
      </Bloque>

      <Bloque titulo="Personajes">
        <ul className="mb-3">{personajes.map((p) => {
          const puesto = tablero.fichas.some((f) => f.personaje === p.id)
          return <li key={p.id} className="flex min-h-12 items-center gap-2.5"><i className="size-5 shrink-0 rounded-full" style={{ background: p.color }} /><span className="min-w-0 flex-1"><strong>{p.nombre}</strong> <span className="text-sm text-tinta-2">{p.dueno ? nombreDe(p.dueno) : 'PNJ'}</span></span>
            {p.completo && mapa && (!puesto || !p.dueno) && <button className="boton-papel" onClick={() => ponerFicha({ personaje: p.id })}>Al tablero</button>}
            {p.completo && <button className="boton-papel" onClick={() => alElegirPj(p.id)}>Hoja</button>}</li>
        })}</ul>
        <CrearPersonaje alCrear={alElegirPj} />
      </Bloque>

      {gm && <Bloque titulo="Mapas">
        <ul className="mb-3">{tablero.mapas.map((m) => (
          <li key={m.id} className="flex min-h-12 items-center gap-2"><span className="min-w-0 flex-1 truncate">{m.id === tablero.activo ? <strong>{m.nombre} (en la mesa)</strong> : m.nombre}</span>
            {m.id !== tablero.activo && <button className="boton-papel" onClick={() => intenta('mapa.activar', { mapa: m.id })}>Mostrar</button>}
            <Borrar alConfirmar={() => intenta('mapa.borrar', { mapa: m.id })} /></li>))}</ul>
        <div className="flex flex-wrap gap-2"><label className="boton-sangre cursor-pointer focus-within:outline-2">{subiendo ? 'Subiendo…' : 'Subir imagen'}<input type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" disabled={subiendo} onChange={subir} /></label>
          <button className="boton-papel" onClick={() => intenta('mapa.crear', { nombre: `Escena ${tablero.mapas.length + 1}` })}>Mapa en blanco</button></div>
        {mapa && <div className="mt-3 space-y-2"><label className="block"><span className="etiqueta">Nombre del mapa en la mesa</span><Texto valor={mapa.nombre} maxLength={80} alGuardar={(v) => intenta('mapa.editar', { mapa: mapa.id, nombre: v })} /></label>
          <label className="flex min-h-10 items-center gap-2.5"><input type="checkbox" className="size-5 accent-sangre" checked={mapa.cuadricula} onChange={(e) => intenta('mapa.editar', { mapa: mapa.id, cuadricula: e.target.checked })} />Cuadrícula</label>
          <label className="block"><span className="etiqueta">Tamaño de la casilla: {mapa.casilla}</span><input type="range" min="30" max="200" step="5" className="w-full accent-sangre" key={mapa.id + '-' + mapa.casilla} defaultValue={mapa.casilla} onPointerUp={(e) => +e.target.value !== mapa.casilla && intenta('mapa.editar', { mapa: mapa.id, casilla: +e.target.value })} onKeyUp={(e) => +e.target.value !== mapa.casilla && intenta('mapa.editar', { mapa: mapa.id, casilla: +e.target.value })} /></label></div>}
      </Bloque>}
      <button className="boton-papel" onClick={() => ir('/')}>Volver a mis partidas</button>
    </div>
  )
}

/** Controles de la ficha tocada en el tablero. */
export function FichaElegida({ ficha, alElegirPj, alCerrar }) {
  const { gm, hacer, personajes } = useMesa()
  const pj = personajes.find((p) => p.id === ficha.personaje)
  const editar = (d) => hacer('ficha.editar', { ficha: ficha.id, ...d }).catch(() => {})
  return (
    <div className="papel absolute bottom-3 left-3 z-10 max-w-[calc(100%-5rem)] rounded-md p-3 shadow-xl">
      <div className="flex items-center justify-between gap-4"><strong className="text-lg">{ficha.nombre}</strong><button className="px-2 text-xl" aria-label="Cerrar" onClick={alCerrar}>×</button></div>
      <div className="mt-1 flex flex-wrap items-center gap-2">
        {pj?.completo && <button className="boton-papel" onClick={() => alElegirPj(pj.id)}>Hoja</button>}
        {gm && <><button className="boton-papel" onClick={() => editar({ oculta: !ficha.oculta })}>{ficha.oculta ? 'Mostrar' : 'Ocultar'}</button><Paso etiqueta="tamaño" valor={ficha.tamano} min={1} max={6} alCambiar={(v) => editar({ tamano: v })} /></>}
        {ficha.movible && <Borrar texto="Quitar" alConfirmar={() => hacer('ficha.borrar', { ficha: ficha.id }).then(alCerrar, () => {})} />}
      </div>
    </div>)
}
