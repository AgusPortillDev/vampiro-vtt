import { useState } from 'react'
import { Carta } from './Carta.jsx'
import { nombreRasgo } from './dialogos.jsx'
import { Borrar, Dialogo, Paso, useMesa } from './ui.jsx'

const TIPOS = { poder: 'Poder (carta)', disciplina: 'Disciplina', clan: 'Clan', depredador: 'Tipo de Depredador', ventaja: 'Ventaja o Defecto' }
const DURACIONES = { pasiva: 'Pasiva', escena: 'Una escena', turno: 'Un turno', noche: 'Una noche', instantanea: 'Instantánea', libre: 'Hasta que termines' }
const EFECTOS = { disciplina: 'Puntos de Disciplina', especialidad: 'Especialidad', ventaja: 'Ventaja o Defecto', reparto: 'Repartir puntos entre Ventajas', humanidad: 'Humanidad', potencia: 'Potencia de Sangre' }

const nuevo = {
  poder: { disciplina: 'animalismo', nivel: 1, coste: 1, coste_max: 1, maculas: 0, reserva: [], contra: [], dificultad: 2, duracion: 'escena', amalgama: {} },
  disciplina: { resonancia: '' },
  clan: { apodo: '', prohibicion: '', disciplinas: [], compulsion: { nombre: '', texto: '' }, efectos: [] },
  depredador: { clanes_vetados: [], efectos: [] },
  ventaja: { clase: 'merito', puntos: [1] },
}
const paraEditar = (tipo, x) => tipo === 'poder'
  ? { ...x, coste: x.coste.min, coste_max: x.coste.max, maculas: x.coste.maculas || 0, duracion: x.duracion.tipo, dificultad: x.dificultad || 2 }
  : tipo === 'clan' ? { ...x, compulsion: x.compulsion || { nombre: '', texto: '' } } : x

const Campo = ({ nombre, children }) => <label className="block"><span className="etiqueta">{nombre}</span>{children}</label>
const Numero = ({ nombre, ...p }) => <div className="flex items-center justify-between gap-3"><span className="font-bold">{nombre}</span><Paso etiqueta={nombre} {...p} /></div>

function Varios({ nombre, opciones, valor, max, alCambiar }) {
  return (
    <fieldset><legend className="etiqueta">{nombre}</legend><div className="flex flex-wrap gap-1.5">
      {opciones.map(([k, n]) => { const si = valor.includes(k); return <button key={k} type="button" aria-pressed={si} disabled={!si && valor.length >= max} className={si ? 'boton-sangre min-h-9 px-2.5' : 'boton-papel min-h-9 px-2.5'} onClick={() => alCambiar(si ? valor.filter((x) => x !== k) : [...valor, k])}>{n}</button> })}
    </div></fieldset>)
}

function Reserva({ nombre, vacio, valor, alCambiar }) {
  const { catalogo: cat } = useMesa()
  const poner = (i, v) => alCambiar([0, 1].map((j) => (j === i ? v : valor[j])).filter(Boolean))
  return (
    <fieldset><legend className="etiqueta">{nombre}</legend><div className="grid grid-cols-2 gap-2">{[0, 1].map((i) => (
      <select key={i} aria-label={`${nombre}, rasgo ${i + 1}`} className="campo" value={valor[i] || ''} disabled={i > 0 && !valor[0]} onChange={(e) => poner(i, e.target.value)}>
        <option value="">{i ? 'Nada más' : vacio}</option>
        {[['Atributos', cat.atributos], ['Habilidades', cat.habilidades], ['Disciplinas', cat.disciplina]].map(([n, g]) => <optgroup key={n} label={n}>{Object.entries(g).map(([k, x]) => <option key={k} value={k}>{x.nombre}</option>)}</optgroup>)}
      </select>))}</div></fieldset>)
}

/** Constructor de lo que un Clan o Depredador añade solo a la hoja. */
function Efectos({ valor, alCambiar }) {
  const { catalogo: cat } = useMesa()
  const primera = (t) => t === 'disciplina' ? { id: 'animalismo' } : t === 'especialidad' ? { habilidad: 'academicismo', nombre: '' } : t === 'ventaja' ? { id: 'aliados', puntos: 1, nota: '' } : { id: 'aliados' }
  const crear = (tipo) => ['humanidad', 'potencia'].includes(tipo) ? { tipo, valor: 1 } : { tipo, puntos: tipo === 'reparto' ? 3 : 1, opciones: [primera(tipo)] }
  const poner = (i, e) => alCambiar(valor.map((x, j) => (j === i ? e : x)))
  return (
    <fieldset className="border-t border-hueso-3 pt-3">
      <legend className="pr-2 font-extrabold">Se añade solo a la hoja</legend>
      {valor.map((e, i) => {
        const op = (n, c) => poner(i, { ...e, opciones: e.opciones.map((o, j) => (j === n ? { ...o, ...c } : o)) })
        const ventajas = <>{Object.values(cat.ventaja).map((v) => <option key={v.id} value={v.id}>{v.nombre}{v.clase.startsWith('defecto') ? ' (Defecto)' : ''}</option>)}</>
        return (
          <div key={i} className="mb-3 rounded-md bg-hueso-2 p-3">
            <div className="mb-2 flex items-center justify-between"><strong>{EFECTOS[e.tipo]}</strong><button type="button" className="px-2 text-xl" aria-label="Quitar este efecto" onClick={() => alCambiar(valor.filter((_, j) => j !== i))}>×</button></div>
            {'valor' in e && <Numero nombre="Cambio" valor={e.valor} min={-3} max={3} alCambiar={(v) => poner(i, { ...e, valor: v })} />}
            {['disciplina', 'reparto'].includes(e.tipo) && <Numero nombre="Puntos" valor={e.puntos} min={1} max={e.tipo === 'reparto' ? 5 : 3} alCambiar={(v) => poner(i, { ...e, puntos: v })} />}
            {e.opciones?.map((o, n) => (
              <div key={n} className="mt-2 flex flex-wrap items-center gap-2">
                {e.tipo === 'disciplina' && <select aria-label="Disciplina" className="campo w-auto flex-1" value={o.id} onChange={(x) => op(n, { id: x.target.value })}>{Object.values(cat.disciplina).map((d) => <option key={d.id} value={d.id}>{d.nombre}</option>)}</select>}
                {e.tipo === 'especialidad' && <><select aria-label="Habilidad" className="campo w-auto flex-1" value={o.habilidad} onChange={(x) => op(n, { habilidad: x.target.value })}>{Object.entries(cat.habilidades).map(([k, h]) => <option key={k} value={k}>{h.nombre}</option>)}</select><input aria-label="Nombre de la Especialidad" className="campo w-auto min-w-0 flex-1" placeholder="Nombre" required maxLength={60} value={o.nombre} onChange={(x) => op(n, { nombre: x.target.value })} /></>}
                {['ventaja', 'reparto'].includes(e.tipo) && <select aria-label="Ventaja" className="campo w-auto min-w-0 flex-1" value={o.id} onChange={(x) => op(n, e.tipo === 'ventaja' ? { id: x.target.value, puntos: cat.ventaja[x.target.value].puntos[0] } : { id: x.target.value })}>{ventajas}</select>}
                {e.tipo === 'ventaja' && <select aria-label="Puntos" className="campo w-auto" value={o.puntos} onChange={(x) => op(n, { puntos: +x.target.value })}>{(cat.ventaja[o.id]?.puntos || [1]).map((p) => <option key={p}>{p}</option>)}</select>}
                {e.opciones.length > 1 && <button type="button" className="px-2 text-xl" aria-label="Quitar opción" onClick={() => poner(i, { ...e, opciones: e.opciones.filter((_, j) => j !== n) })}>×</button>}
              </div>))}
            {e.opciones?.length < 8 && <button type="button" className="mt-2 min-h-9 font-bold underline underline-offset-4" onClick={() => poner(i, { ...e, opciones: [...e.opciones, primera(e.tipo)] })}>{e.tipo === 'reparto' ? 'Añadir otra Ventaja' : 'Añadir alternativa a elegir'}</button>}
          </div>)
      })}
      {valor.length < 12 && <select aria-label="Añadir efecto" className="campo" value="" onChange={(e) => alCambiar([...valor, crear(e.target.value)])}><option value="">Añadir un efecto</option>{Object.entries(EFECTOS).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select>}
    </fieldset>
  )
}

function Editor({ tipo, original, alCerrar }) {
  const { catalogo: cat, hacer } = useMesa()
  const [d, setD] = useState(original ? paraEditar(tipo, original) : { nombre: '', resumen: '', ...nuevo[tipo] })
  const [error, setError] = useState('')
  const c = (k, v) => setD((x) => ({ ...x, [k]: v }))
  const guardar = (e) => {
    e.preventDefault()
    hacer('homebrew.guardar', { ...(original ? { clave: original.id } : { tipo }), contenido: d }).then(alCerrar, (x) => setError(x.message))
  }
  const am = Object.keys(d.amalgama || {})[0] || ''
  const discs = Object.values(cat.disciplina).map((x) => [x.id, x.nombre])
  return (
    <Dialogo titulo={original ? `Editar ${original.nombre}` : `Crear: ${TIPOS[tipo]}`} ancho="max-w-xl" alCerrar={alCerrar}>
      <form className="space-y-4" onSubmit={guardar}>
        <Campo nombre="Nombre"><input className="campo" required maxLength={60} value={d.nombre} onChange={(e) => c('nombre', e.target.value)} /></Campo>
        <Campo nombre={tipo === 'poder' ? 'Qué hace' : 'Descripción'}><textarea className="campo min-h-20" maxLength={600} value={d.resumen} onChange={(e) => c('resumen', e.target.value)} /></Campo>
        {tipo === 'poder' && <>
          <div className="grid grid-cols-2 gap-3">
            <Campo nombre="Disciplina"><select className="campo" value={d.disciplina} onChange={(e) => c('disciplina', e.target.value)}>{discs.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></Campo>
            <Campo nombre="Duración"><select className="campo" value={d.duracion} onChange={(e) => c('duracion', e.target.value)}>{Object.entries(DURACIONES).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></Campo>
          </div>
          <Numero nombre="Nivel" valor={d.nivel} min={1} max={5} alCambiar={(v) => c('nivel', v)} />
          <Numero nombre="Controles de Enardecimiento" valor={d.coste} max={5} alCambiar={(v) => setD((x) => ({ ...x, coste: v, coste_max: x.coste_max === x.coste ? v : Math.max(v, x.coste_max) }))} />
          <Numero nombre="Controles, como máximo" valor={d.coste_max} min={d.coste} max={5} alCambiar={(v) => c('coste_max', v)} />
          <Numero nombre="Máculas al usarlo" valor={d.maculas} max={5} alCambiar={(v) => c('maculas', v)} />
          <Reserva nombre="Tirada" vacio="Sin tirada" valor={d.reserva} alCambiar={(v) => c('reserva', v)} />
          {d.reserva.length > 0 && <Reserva nombre="El objetivo resiste con" vacio="No resiste" valor={d.contra} alCambiar={(v) => c('contra', v)} />}
          {d.reserva.length > 0 && !d.contra.length && <Numero nombre="Dificultad" valor={d.dificultad} min={1} max={10} alCambiar={(v) => c('dificultad', v)} />}
          <Campo nombre="Amalgama"><select className="campo" value={am} onChange={(e) => c('amalgama', e.target.value ? { [e.target.value]: 1 } : {})}><option value="">Ninguna</option>{discs.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></Campo>
          {am && <Numero nombre="Nivel de la Amalgama" valor={d.amalgama[am]} min={1} max={5} alCambiar={(v) => c('amalgama', { [am]: v })} />}
          <div className="flex justify-center rounded-md bg-hueso-2 py-4"><Carta poder={{ ...d, nombre: d.nombre || 'Sin nombre', tipo: 'poder', homebrew: true, coste: { min: d.coste, max: Math.max(d.coste, d.coste_max) }, duracion: { texto: DURACIONES[d.duracion] } }} /></div>
        </>}
        {tipo === 'disciplina' && <Campo nombre="Resonancia"><select className="campo" value={d.resonancia} onChange={(e) => c('resonancia', e.target.value)}><option value="">Ninguna</option>{Object.entries(cat.resonancias).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></Campo>}
        {tipo === 'ventaja' && <>
          <Campo nombre="Clase"><select className="campo" value={d.clase} onChange={(e) => c('clase', e.target.value)}><option value="merito">Mérito</option><option value="trasfondo">Trasfondo</option><option value="defecto">Defecto</option></select></Campo>
          <Varios nombre="Puntuaciones posibles" max={6} opciones={[1, 2, 3, 4, 5, 6].map((n) => [n, n])} valor={d.puntos} alCambiar={(v) => c('puntos', v)} /></>}
        {tipo === 'clan' && <>
          <Campo nombre="Apodo"><input className="campo" maxLength={60} value={d.apodo} onChange={(e) => c('apodo', e.target.value)} /></Campo>
          <Varios nombre="Disciplinas propias (ninguna: a elegir libremente)" max={4} opciones={discs} valor={d.disciplinas} alCambiar={(v) => c('disciplinas', v)} />
          <Campo nombre="Prohibición. Escribe {sev} donde vaya la Severidad"><textarea className="campo" maxLength={400} value={d.prohibicion} onChange={(e) => c('prohibicion', e.target.value)} /></Campo>
          <Campo nombre="Compulsión"><input className="campo" placeholder="Nombre" maxLength={60} value={d.compulsion.nombre} onChange={(e) => c('compulsion', { ...d.compulsion, nombre: e.target.value })} /></Campo>
          {d.compulsion.nombre && <textarea aria-label="Texto de la Compulsión" className="campo" placeholder="Qué le hace al personaje" maxLength={300} value={d.compulsion.texto} onChange={(e) => c('compulsion', { ...d.compulsion, texto: e.target.value })} />}</>}
        {tipo === 'depredador' && <Varios nombre="Clanes que no pueden elegirlo" max={20} opciones={Object.values(cat.clan).filter((x) => !x.sangre_debil).map((x) => [x.id, x.nombre])} valor={d.clanes_vetados} alCambiar={(v) => c('clanes_vetados', v)} />}
        {d.efectos && <Efectos valor={d.efectos} alCambiar={(v) => c('efectos', v)} />}
        {error && <p role="alert" className="font-bold text-sangre">{error}</p>}
        <button className="boton-sangre w-full text-lg">Guardar</button>
      </form>
    </Dialogo>
  )
}

export default function Homebrew() {
  const { catalogo: cat, gm, hacer } = useMesa()
  const [editor, setEditor] = useState(null)
  const grupos = Object.keys(TIPOS).map((t) => [t, Object.values(cat[t]).filter((x) => x.homebrew)])
  const vacio = grupos.every(([, l]) => !l.length)
  return (
    <div className="px-4 py-4">
      <p className="mb-3 text-[15px] text-tinta-2">{gm ? 'Lo que crees aquí se suma al manual solo en esta partida, y los jugadores pueden usarlo al momento.' : 'Contenido que el Narrador ha añadido a esta partida.'}</p>
      {gm && <><h3 className="mb-2 font-extrabold">Crear</h3><div className="mb-5 flex flex-wrap gap-2">{Object.entries(TIPOS).map(([k, n]) => <button key={k} className="boton-papel" onClick={() => setEditor({ tipo: k })}>{n}</button>)}</div></>}
      {grupos.map(([t, l]) => l.length > 0 && <section key={t} className="mb-4"><h3 className="text-lg font-extrabold">{TIPOS[t]}</h3><ul className="divide-y divide-hueso-3/60">{l.map((x) => (
        <li key={x.id} className="py-2.5"><strong>{x.nombre}</strong>{t === 'poder' && <span className="text-tinta-2"> ({cat.disciplina[x.disciplina]?.nombre} {x.nivel}{x.reserva.length > 0 && `, ${x.reserva.map((r) => nombreRasgo(cat, r)).join(' + ')}`})</span>}
          <p className="text-[15px] text-tinta-2">{x.resumen}</p>
          {gm && <div className="mt-1.5 flex gap-2"><button className="boton-papel" onClick={() => setEditor({ tipo: t, original: x })}>Editar</button><Borrar alConfirmar={() => hacer('homebrew.borrar', { clave: x.id }).catch(() => {})} /></div>}</li>))}</ul></section>)}
      {vacio && <p className="py-6 text-center text-tinta-2">Todavía no hay contenido propio.</p>}
      {editor && <Editor {...editor} alCerrar={() => setEditor(null)} />}
    </div>
  )
}
