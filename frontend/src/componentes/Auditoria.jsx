import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { hora, useMesa } from './ui.jsx'

const CAMPOS = { ansia: 'Ansia', salud: 'Salud', voluntad: 'Voluntad', clan: 'Clan', depredador: 'Depredador', poderes: 'Poderes', ventajas: 'Ventajas', especialidades: 'Especialidades', convicciones: 'Convicciones', maculas: 'Máculas', generacion: 'Generación', elecciones: 'Opciones', humanidad: 'Humanidad', potencia: 'Potencia de Sangre', compulsion: 'Compulsión', frenesi: 'Frenesí', letargo: 'Letargo', rubor: 'Rubor de la Vida', resonancia: 'Resonancia', ambicion: 'Ambición', px: 'Experiencia', tamano: 'Tamaño', cuadricula: 'Cuadrícula' }

export default function Auditoria() {
  const { catalogo: cat, partida, personajes, auditoria: nuevas, gm } = useMesa()
  const [quien, setQuien] = useState('')
  const [hist, setHist] = useState({ entradas: [], mas: false })
  const [error, setError] = useState('')
  const pedir = (antes) => api(`partidas/${partida.id}/auditoria?personaje=${quien}${antes ? '&antes=' + antes : ''}`)
    .then((r) => setHist((h) => ({ mas: r.mas, entradas: antes ? [...h.entradas, ...r.entradas] : r.entradas })), (e) => setError(e.message))
  useEffect(() => { pedir() }, [quien])

  const nombre = (id) => cat.clan[id]?.nombre || cat.depredador[id]?.nombre || cat.poder[id]?.nombre || cat.disciplina[id]?.nombre || cat.ventaja[id]?.nombre || cat.atributos[id]?.nombre || cat.habilidades[id]?.nombre || cat.resonancias[id]
  const campo = (c) => { const [g, k] = c.split('.'); return k ? nombre(k) || k : CAMPOS[g] || g[0].toUpperCase() + g.slice(1) }
  const valor = (v) => {
    if (v === null || v === undefined || v === '') return 'nada'
    if (v === true) return 'sí'
    if (v === false) return 'no'
    if (Array.isArray(v)) return v.length ? v.map(valor).join(', ') : 'nada'
    if (typeof v !== 'object') return nombre(v) || String(v)
    if ('sup' in v) return `${v.sup} superficial y ${v.agr} agravado`
    if ('puntos' in v && 'id' in v) return `${valor(v.id)} ${v.puntos}`
    if ('habilidad' in v) return `${valor(v.habilidad)} (${v.nombre})`
    if ('conviccion' in v) return `${v.conviccion || 'sin escribir'} (${v.piedra || 'sin Piedra'})`
    if ('principal' in v) return `principal ${valor(v.principal)}, secundaria ${valor(v.secundaria)}, ${Object.keys(v.clan).length + Object.keys(v.depredador).length} opciones elegidas`
    if ('intensa' in v) return v.tipo ? valor(v.tipo) + (v.intensa ? ' intensa' : '') : 'nada'
    return v.nombre || v.tipo || 'contenido completo'
  }
  const filtradas = nuevas.filter((a) => !quien || String(a.personaje) === quien)
  const vistas = new Set(filtradas.map((a) => a.id))
  const lista = [...filtradas, ...hist.entradas.filter((a) => !vistas.has(a.id))]

  return (
    <div className="px-4 py-4">
      <p className="mb-3 text-[15px] text-tinta-2">{gm ? 'Todo lo que se modifica en la partida, quién lo hizo y cuándo. Nadie puede editarlo ni borrarlo.' : 'Los cambios en tus personajes, quién los hizo y cuándo.'}</p>
      <select aria-label="Filtrar por personaje" className="campo" value={quien} onChange={(e) => setQuien(e.target.value)}><option value="">Todos los cambios</option>{personajes.filter((p) => p.completo).map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}</select>
      {error && <p className="mt-3 text-sangre">{error}</p>}
      <ol className="mt-2 divide-y divide-hueso-3/60">{lista.map((a) => (
        <li key={a.id} className="py-2.5">
          <p className="flex justify-between gap-3"><strong>{a.autor}</strong><time className="text-sm text-tinta-2">{hora(a.creado)}</time></p>
          <p>{a.accion}: {a.objeto}</p>
          {a.cambios.map((c, i) => <p key={i} className="text-[15px] break-words text-tinta-2"><span className="font-bold">{campo(c.campo)}:</span> de {valor(c.antes)} a <span className="text-tinta">{valor(c.despues)}</span></p>)}
        </li>))}</ol>
      {!lista.length && !error && <p className="py-8 text-center text-tinta-2">Todavía no hay cambios.</p>}
      {hist.mas && <button className="boton-papel mt-3 w-full" onClick={() => pedir(hist.entradas.at(-1).id)}>Ver anteriores</button>}
    </div>
  )
}
