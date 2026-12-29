import { useEffect, useRef, useState } from 'react'
import { Gotas, hora, useMesa } from './ui.jsx'

function Dado({ v, ansia, i, elegible, elegido, alElegir }) {
  const exito = v >= 6
  const tono = ansia
    ? exito ? 'bg-sangre border-sangre text-white' : v === 1 ? 'border-sangre bg-tinta text-sangre-2' : 'border-sangre text-sangre'
    : exito ? 'bg-tinta border-tinta text-hueso' : 'border-hueso-3 text-tinta-2'
  const cls = `dado grid size-8 place-items-center rounded-[5px] border-2 font-bold tabular-nums ${tono} ${elegido ? 'ring-3 ring-[#c98a1b]' : ''}`
  const txt = v === 10 ? '✦' : v
  const nombre = `${v}${ansia ? ' en dado de Ansia' : ''}`
  if (elegible) return <button type="button" className={cls} style={{ animationDelay: i * 35 + 'ms' }} aria-pressed={elegido} aria-label={`Repetir el ${nombre}`} onClick={alElegir}>{txt}</button>
  return <span className={cls} style={{ animationDelay: i * 35 + 'ms' }} aria-label={nombre}>{txt}</span>
}

const veredicto = (t) => t.conflictivo ? ['Crítico conflictivo', 'text-sangre'] : t.critico ? ['Victoria crítica', 'text-tinta']
  : t.bestial ? ['Fallo bestial', 'text-sangre'] : t.fallo_total ? ['Fallo total', 'text-tinta-2'] : t.victoria ? ['Victoria', 'text-tinta'] : ['Fallo', 'text-tinta-2']

export function Tirada({ evento }) {
  const { yo, hacer, personajes } = useMesa()
  const { tirada: t, partes, repetida, sin_voluntad } = evento.datos
  const [elegidos, setElegidos] = useState(null)
  const mia = evento.autor === yo.id && !repetida && !sin_voluntad && t.normales.length > 0
  const pj = personajes.find((p) => p.id === evento.personaje)
  const [texto, color] = veredicto(t)
  const alternar = (i) => setElegidos((e) => (e.includes(i) ? e.filter((x) => x !== i) : e.length < 3 ? [...e, i] : e))

  return (
    <div>
      <div className="my-2 flex flex-wrap gap-1.5">
        {t.normales.map((v, i) => <Dado key={'n' + i} v={v} i={i} elegible={!!elegidos} elegido={elegidos?.includes(i)} alElegir={() => alternar(i)} />)}
        {t.ansia.map((v, i) => <Dado key={'a' + i} v={v} i={t.normales.length + i} ansia />)}
      </div>
      <p><strong className={`text-lg ${color}`}>{texto}</strong>{' '}
        <span className="text-tinta-2">{t.exitos} {t.exitos === 1 ? 'éxito' : 'éxitos'} contra {t.dificultad}{t.contienda && ' del oponente'}{t.victoria && `, margen ${t.margen}`}</span></p>
      {partes?.length > 0 && <p className="text-sm text-tinta-2">{partes.map((p) => `${p.nombre} ${p.valor < 0 ? '−' + -p.valor : p.valor}`).join(' + ').replaceAll('+ Impedido', ', Impedido')}</p>}
      {repetida && <p className="text-sm text-tinta-2">Repitió {repetida.length} {repetida.length === 1 ? 'dado' : 'dados'} con Voluntad.</p>}
      <div className="mt-1.5 flex flex-wrap gap-2 empty:hidden">
        {mia && !elegidos && <button className="boton-papel" onClick={() => setElegidos(t.normales.map((v, i) => [v, i]).filter(([v]) => v < 6).slice(0, 3).map(([, i]) => i))}>Repetir dados</button>}
        {mia && elegidos && <>
          <button className="boton-sangre" disabled={!elegidos.length} onClick={() => hacer('tirada.repetir', { evento: evento.id, dados: elegidos }).finally(() => setElegidos(null))}>Repetir {elegidos.length} por 1 de Voluntad</button>
          <button className="boton-papel" onClick={() => setElegidos(null)}>Cancelar</button></>}
        {t.bestial && evento.autor === yo.id && pj?.completo && !pj.datos.compulsion && !elegidos &&
          <button className="boton-papel" onClick={() => hacer('compulsion.tirar', { personaje: pj.id })}>Tirar Compulsión</button>}
      </div>
    </div>
  )
}

function Control({ control }) {
  const n = control.controles.length
  const subio = control.ansia - control.antes
  return (
    <div className="mt-2 rounded-md bg-hueso-2 px-2.5 py-2">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <span className="font-bold">{n === 1 ? 'Control de Enardecimiento' : `${n} controles de Enardecimiento`}</span>
        <span className="flex gap-1.5">{control.controles.map((c, i) => (
          <span key={i} className={`flex gap-1 rounded-[5px] border-2 px-1.5 font-bold tabular-nums ${c.exito ? 'border-tinta-2' : 'border-sangre text-sangre'}`}>{c.dados.join(' / ')}</span>))}</span>
      </div>
      <div className="mt-1 flex items-center gap-2"><Gotas ansia={control.ansia} antes={control.antes} clase="size-5" />
        <strong className={subio ? 'text-sangre' : ''}>{subio ? `El Ansia sube de ${control.antes} a ${control.ansia}` : `El Ansia sigue en ${control.ansia}`}</strong></div>
      {control.frenesi && <p className="mt-1 font-bold text-sangre">Falló con Ansia 5: prueba de Frenesí de hambre.</p>}
      {control.letargo && <p className="mt-1 font-bold text-sangre">Cae en Letargo.</p>}
    </div>
  )
}

export function Evento({ e }) {
  const { catalogo } = useMesa()
  const d = e.datos
  if (e.tipo === 'sistema') return <p className="text-center text-tinta-2 italic">{d.texto}</p>
  if (e.tipo === 'chat') return <p className="break-words whitespace-pre-wrap">{d.texto}</p>
  if (e.tipo === 'dano') return <p>{d.nombre} marca <strong>{d.marcado}</strong> de daño {d.tipo === 'agr' ? 'agravado' : 'superficial'} a la {d.registro === 'salud' ? 'Salud' : 'Voluntad'}{d.marcado !== d.bruto && ` (${d.bruto} antes de reducir)`}.{d.letargo && <strong className="text-sangre"> Fuera de combate.</strong>}</p>
  if (e.tipo === 'compulsion') return <p><strong>{d.nombre} sufre una Compulsión: {d.titulo}.</strong> {d.texto}</p>
  return (
    <div>
      <p className="text-lg leading-tight font-bold">{e.tipo === 'carta' ? `${d.nombre} usa ${d.titulo}` : e.tipo === 'tirada' ? `${d.nombre}${d.titulo ? ': ' + d.titulo : ' tira'}` : `${d.nombre}. ${d.titulo}`}{d.objetivo && `${d.tirada ? ' contra' : ' sobre'} ${d.objetivo}`}</p>
      {e.tipo === 'carta' && catalogo.poder[d.carta] && <p className="text-sm text-tinta-2">{catalogo.poder[d.carta].resumen}</p>}
      {d.ansia && <p className="mt-1 flex items-center gap-2"><Gotas ansia={d.ansia[1]} clase="size-5" /><strong>{d.ansia[0] === d.ansia[1] ? `El Ansia sigue en ${d.ansia[1]}` : `Ansia de ${d.ansia[0]} a ${d.ansia[1]}`}</strong></p>}
      {d.resonancia?.tipo && <p className="text-sm text-tinta-2">Resonancia {catalogo.resonancias[d.resonancia.tipo].toLowerCase()}{d.resonancia.intensa && ', intensa'}.</p>}
      {d.peajes?.map((p) => <p key={p} className="text-sm font-bold text-sangre">{p}</p>)}
      {d.tirada && <Tirada evento={e} />}
      {d.voluntad > 0 && <p className="text-sm text-tinta-2">Gasta {d.voluntad} de Voluntad.</p>}
      {d.maculas > 0 && <p className="text-sm font-bold text-sangre">Gana {d.maculas} {d.maculas === 1 ? 'Mácula' : 'Máculas'}.</p>}
      {d.control && <Control control={d.control} />}
    </div>
  )
}

export default function Registro() {
  const { eventos, yo, hacer, gm } = useMesa()
  const [texto, setTexto] = useState('')
  const [secreto, setSecreto] = useState(false)
  const lista = useRef(null)
  const abajo = useRef(true)
  useEffect(() => { if (abajo.current) lista.current.scrollTop = lista.current.scrollHeight }, [eventos])

  const enviar = (e) => {
    e.preventDefault()
    abajo.current = true
    if (texto.trim()) hacer('chat', { texto, secreto }).then(() => setTexto(''), () => {})
  }
  return (
    <div className="flex h-full flex-col">
      <ol ref={lista} onScroll={(e) => { const l = e.currentTarget; abajo.current = l.scrollHeight - l.scrollTop - l.clientHeight < 60 }} className="min-h-0 flex-1 divide-y divide-hueso-3/60 overflow-y-auto px-4">
        {eventos.map((e) => (
          <li key={e.id} className="py-3">
            {e.tipo !== 'sistema' && <p className="mb-0.5 flex justify-between gap-2 text-sm text-tinta-2"><span className="font-bold">{e.autor === yo.id ? 'Tú' : e.autor_nombre}{e.secreto && ' (en secreto)'}</span><time>{hora(e.creado)}</time></p>}
            <Evento e={e} />
          </li>
        ))}
        {!eventos.length && <li className="py-8 text-center text-tinta-2">Aquí aparecerán las tiradas, las cartas usadas y los mensajes.</li>}
      </ol>
      <form onSubmit={enviar} className="flex flex-wrap items-center gap-2 border-t border-hueso-3 p-3">
        <input className="campo min-w-0 flex-1" aria-label="Mensaje" placeholder="Escribe a la mesa" maxLength={1000} value={texto} onChange={(e) => setTexto(e.target.value)} />
        <button className="boton-sangre">Enviar</button>
        <label className="flex min-h-8 w-full items-center gap-2 text-sm"><input type="checkbox" className="size-4 accent-sangre" checked={secreto} onChange={(e) => setSecreto(e.target.checked)} />{gm ? 'Nota privada: solo la ves tú' : 'Solo para el Narrador'}</label>
      </form>
    </div>
  )
}
