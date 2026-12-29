import { useEffect, useRef, useState } from 'react'
import { arte } from './Carta.jsx'
import { Borrar, Casillas, Dialogo, Gotas, Paso, Puntos, Texto, useMesa } from './ui.jsx'

const CLASES = { merito: 'Mérito', trasfondo: 'Trasfondo', defecto: 'Defecto', merito_debil: 'Mérito de Sangre Débil', defecto_debil: 'Defecto de Sangre Débil' }
const CATEGORIAS = { fisico: 'Físicos', social: 'Sociales', mental: 'Mentales' }

const Seccion = ({ titulo, children, abierta = true }) => (
  <details open={abierta} className="border-t border-hueso-3 py-3">
    <summary className="mb-2 text-lg font-extrabold">{titulo}</summary>{children}
  </details>)

function Automatico({ origen }) {
  return origen ? <span className="shrink-0 text-sm text-sangre">{origen}</span> : null
}

/** Opciones que un Clan o un Depredador dejan a elección del jugador. */
function Elecciones({ origen, fuente, pj, editar }) {
  const { catalogo: cat } = useMesa()
  const { datos: d } = pj
  const elegidas = d.elecciones[origen]
  const poner = (i, v) => editar('elecciones', (h) => ({ ...h.elecciones, [origen]: { ...h.elecciones[origen], [i]: typeof v === 'function' ? v(h.elecciones[origen][i]) : v } }))
  return fuente.efectos.map((ef, i) => {
    const ops = (ef.opciones || []).map((o, n) => [n, o]).filter(([, o]) => !o.clanes?.length || o.clanes.includes(d.clan))
    if (!ops.length || (ops.length === 1 && ef.tipo !== 'reparto')) return null
    if (ef.tipo === 'reparto') {
      const r = typeof elegidas[i] === 'object' ? elegidas[i] : {}
      const usado = ops.reduce((s, [, o]) => s + (r[o.id] || 0), 0)
      return (
        <fieldset key={i} className="mt-2">
          <legend className="etiqueta">Reparte {ef.puntos} puntos (quedan {ef.puntos - usado})</legend>
          {ops.map(([n, o]) => <div key={n} className="flex items-center justify-between gap-2 py-0.5"><span>{cat.ventaja[o.id]?.nombre}</span>
            <Paso etiqueta={cat.ventaja[o.id]?.nombre} valor={r[o.id] || 0} max={Math.min(5, (r[o.id] || 0) + ef.puntos - usado)} alCambiar={(v) => poner(i, (antes) => ({ ...(typeof antes === 'object' ? antes : {}), [o.id]: v }))} /></div>)}
        </fieldset>)
    }
    const texto = (o) => ef.tipo === 'disciplina' ? cat.disciplina[o.id]?.nombre
      : ef.tipo === 'especialidad' ? `${cat.habilidades[o.habilidad].nombre} (${o.nombre})`
        : `${cat.ventaja[o.id]?.nombre} ${o.puntos}${o.nota ? ', ' + o.nota : ''}`
    const titulo = { disciplina: `Disciplina, +${ef.puntos}`, especialidad: 'Especialidad', ventaja: 'Ventaja o Defecto' }[ef.tipo]
    return (
      <label key={i} className="mt-2 block"><span className="etiqueta">{titulo}</span>
        <select className={`campo ${elegidas[i] === undefined ? 'border-sangre' : ''}`} value={elegidas[i] ?? ''} onChange={(e) => poner(i, +e.target.value)}>
          <option value="" disabled>Elige una opción</option>{ops.map(([n, o]) => <option key={n} value={n}>{texto(o)}</option>)}</select></label>)
  })
}

const Otorga = ({ pj, nombre }) => {
  const { catalogo: cat } = useMesa()
  const k = pj.calculado
  const cosas = [
    ...Object.values(k.disciplinas).flatMap((x) => x.partes.filter((p) => p.origen === nombre).map((p) => `${x.nombre} +${p.puntos}`)),
    ...k.especialidades.filter((e) => e.origen === nombre).map((e) => `${cat.habilidades[e.habilidad].nombre} (${e.nombre})`),
    ...k.ventajas.filter((v) => v.origen === nombre).map((v) => `${CLASES[cat.ventaja[v.id]?.clase]}: ${cat.ventaja[v.id]?.nombre} ${v.puntos}`),
  ]
  return cosas.length > 0 && <p className="mt-2 text-[15px]"><strong className="text-sangre">Añadido a tu hoja:</strong> {cosas.join('; ')}.</p>
}

function ElegirPoderes({ pj, editar, alCerrar }) {
  const { catalogo: cat } = useMesa()
  const [todas, setTodas] = useState(false)
  const { poderes } = pj.datos
  const discs = Object.keys(todas ? cat.disciplina : pj.calculado.disciplinas)
  const total = (x) => pj.calculado.disciplinas[x]?.total || 0
  return (
    <Dialogo titulo="Elegir Poderes" ancho="max-w-2xl" alCerrar={alCerrar}>
      {!discs.length && <p>Primero elige tu Clan y tus Disciplinas iniciales.</p>}
      {discs.map((x) => (
        <section key={x} className="mb-5">
          <h3 className="mb-1 flex items-baseline justify-between border-b-2 pb-1 text-lg font-extrabold" style={{ borderColor: arte(x)[0] }}>{cat.disciplina[x].nombre}<span className="text-base font-normal text-tinta-2">nivel {total(x)}</span></h3>
          <ul>
            {Object.values(cat.poder).filter((p) => p.disciplina === x).sort((a, b) => (a.tipo !== 'poder') - (b.tipo !== 'poder') || a.nivel - b.nivel).map((p) => {
              const tiene = poderes.includes(p.id)
              const corto = !tiene && (p.nivel > total(x) || Object.entries(p.amalgama).some(([k, n]) => total(k) < n))
              return (
                <li key={p.id}><label className={`flex gap-3 rounded-md px-1.5 py-2 ${tiene ? 'bg-hueso-2' : ''} ${corto ? 'opacity-50' : ''}`}>
                  <input type="checkbox" className="mt-1 size-5 shrink-0 accent-sangre" checked={tiene} disabled={corto} onChange={() => editar('poderes', (h) => (tiene ? h.poderes.filter((q) => q !== p.id) : [...h.poderes, p.id]))} />
                  <span><strong>{p.nivel}. {p.nombre}</strong>{p.tipo !== 'poder' && <span className="text-tinta-2"> ({p.tipo === 'ritual' ? 'ritual' : 'fórmula'})</span>}
                    {Object.keys(p.amalgama).length > 0 && <span className="text-sm text-tinta-2"> Amalgama: {Object.entries(p.amalgama).map(([k, n]) => `${cat.disciplina[k]?.nombre} ${n}`).join(', ')}</span>}
                    <span className="block text-[15px] text-tinta-2">{p.resumen}</span></span>
                </label></li>)
            })}
          </ul>
        </section>))}
      <button className="boton-papel" onClick={() => setTodas(!todas)}>{todas ? 'Ver solo mis Disciplinas' : 'Ver todas las Disciplinas'}</button>
    </Dialogo>
  )
}

function AnadirVentaja({ pj, editar, alCerrar }) {
  const { catalogo: cat } = useMesa()
  const [busca, setBusca] = useState('')
  const debil = !!cat.clan[pj.datos.clan]?.sangre_debil
  const vetadas = cat.clan[pj.datos.clan]?.ventajas_vetadas || []
  const lista = Object.values(cat.ventaja).filter((v) => (debil || !v.clase.endsWith('debil')) && !vetadas.includes(v.id) && (v.nombre + v.grupo).toLowerCase().includes(busca.toLowerCase()))
  const poner = (v, n) => { editar('ventajas', (h) => [...h.ventajas, { id: v.id, puntos: n, nota: '' }]); alCerrar() }
  return (
    <Dialogo titulo="Añadir Ventaja o Defecto" ancho="max-w-xl" alCerrar={alCerrar}>
      <input className="campo mb-3" aria-label="Buscar" placeholder="Buscar" value={busca} onChange={(e) => setBusca(e.target.value)} />
      {Object.entries(CLASES).map(([clase, nombre]) => {
        const suyas = lista.filter((v) => v.clase === clase)
        return suyas.length > 0 && <section key={clase} className="mb-4"><h3 className="text-lg font-extrabold">{nombre}s</h3>
          <ul className="divide-y divide-hueso-3/70">{suyas.map((v) => (
            <li key={v.id} className="py-2"><strong>{v.nombre}</strong> <span className="text-[15px] text-tinta-2">{v.resumen}</span>
              <span className="mt-1 flex flex-wrap gap-1.5">{v.puntos.map((n) => <button key={n} className="boton-papel min-w-10 px-2" aria-label={`${v.nombre}, ${n} puntos`} onClick={() => poner(v, n)}>{n}</button>)}</span></li>))}</ul></section>
      })}
    </Dialogo>
  )
}

/**
 * Edita la hoja de uno en uno. Si `valor` es una función recibe los datos ya
 * confirmados por el servidor, así dos toques seguidos no se pisan entre sí.
 */
function useEditar(pj) {
  const { hacer } = useMesa()
  const datos = useRef(pj?.datos), cola = useRef(Promise.resolve()), enCurso = useRef(0)
  useEffect(() => { if (!enCurso.current) datos.current = pj?.datos }, [pj?.datos])
  return (campo, valor) => {
    enCurso.current++
    cola.current = cola.current
      .then(() => hacer('personaje.editar', { personaje: pj.id, campo, valor: typeof valor === 'function' ? valor(datos.current) : valor }))
      .then((r) => { datos.current = r.datos }, () => {})
      .finally(() => { enCurso.current-- })
  }
}

export default function Hoja({ pj, abrirCarta }) {
  const { catalogo: cat, hacer, gm, partida } = useMesa()
  const [dialogo, setDialogo] = useState(null)
  const [esp, setEsp] = useState({ habilidad: 'academicismo', nombre: '' })
  const editar = useEditar(pj)
  if (!pj) return <p className="p-6 text-center text-tinta-2">Crea o elige un personaje en la pestaña Mesa para ver su hoja.</p>
  const { datos: d, calculado: k } = pj
  const vampiro = d.tipo === 'vampiro'
  const clan = cat.clan[d.clan], dep = cat.depredador[d.depredador]
  const propias = clan?.disciplinas_libres || !clan?.disciplinas.length ? Object.keys(cat.disciplina).filter((x) => x !== 'alquimia') : clan.disciplinas
  const quitar = (campo, i) => editar(campo, (h) => h[campo].filter((_, j) => j !== i))
  let nEsp = 0, nVen = 0

  return (
    <div className="@container mx-auto max-w-3xl px-4 pt-4 pb-10">
      <div className="flex items-center gap-2">
        <input type="color" aria-label="Color de la ficha" className="size-10 shrink-0 rounded-md border border-hueso-3 bg-transparent p-1" key={pj.color} defaultValue={pj.color} onBlur={(e) => e.target.value !== pj.color && hacer('personaje.renombrar', { personaje: pj.id, nombre: pj.nombre, color: e.target.value }).catch(() => {})} />
        <div className="min-w-0 flex-1 [&_input]:border-transparent [&_input]:bg-transparent [&_input]:px-1 [&_input]:text-2xl [&_input]:font-extrabold"><Texto aria-label="Nombre" valor={pj.nombre} maxLength={80} alGuardar={(v) => hacer('personaje.renombrar', { personaje: pj.id, nombre: v, color: pj.color }).catch(() => {})} /></div>
      </div>
      {gm && <label className="mt-2 flex items-center gap-3"><span className="shrink-0 text-sm font-bold text-tinta-2">Lo lleva</span><select className="campo" value={pj.dueno ?? ''} onChange={(e) => hacer('personaje.asignar', { personaje: pj.id, usuario: e.target.value ? +e.target.value : null }).catch(() => {})}>
        <option value="">El Narrador (PNJ)</option>{partida.miembros.filter((m) => m.rol === 'jugador').map((m) => <option key={m.id} value={m.id}>{m.nombre}</option>)}</select></label>}

      {k.avisos.length > 0 && <details className="mt-3 rounded-md bg-hueso-2 px-3 py-2"><summary className="font-bold">{k.avisos.length === 1 ? 'Falta 1 paso' : `Faltan ${k.avisos.length} pasos`} de creación</summary>
        <ul className="mt-1 list-disc pl-5 text-[15px]">{k.avisos.map((a) => <li key={a}>{a}</li>)}</ul></details>}

      {vampiro && <div className="mt-4 mb-3 space-y-4">
        <div>
          <label><span className="etiqueta">Clan</span><select className="campo text-lg font-bold" value={d.clan} onChange={(e) => editar('clan', e.target.value)}>
            <option value="">Elige tu Clan</option>{Object.values(cat.clan).map((c) => <option key={c.id} value={c.id}>{c.nombre}{c.homebrew && ' (homebrew)'}</option>)}</select></label>
          {clan && <>
            {k.prohibicion && <p className="mt-1.5 text-[15px]"><strong>Prohibición:</strong> {k.prohibicion}</p>}
            {k.compulsion_clan && <p className="mt-1 text-[15px]"><strong>Compulsión, {k.compulsion_clan.nombre}:</strong> {k.compulsion_clan.texto}</p>}
            {!clan.sangre_debil && <div className="mt-2 grid grid-cols-2 gap-3">{[['principal', 'secundaria', 2], ['secundaria', 'principal', 1]].map(([campo, otro, n]) => (
              <label key={campo}><span className="etiqueta">Disciplina con {n} {n === 1 ? 'punto' : 'puntos'}</span><select className={`campo ${d.elecciones[campo] ? '' : 'border-sangre'}`} value={d.elecciones[campo]} onChange={(e) => { const v = e.target.value; editar('elecciones', (h) => ({ ...h.elecciones, [campo]: v, ...(h.elecciones[otro] === v ? { [otro]: '' } : {}) })) }}>
                <option value="">Elige</option>{propias.map((x) => <option key={x} value={x}>{cat.disciplina[x]?.nombre}</option>)}</select></label>))}</div>}
            <Elecciones origen="clan" fuente={clan} pj={pj} editar={editar} /><Otorga pj={pj} nombre={clan.nombre} />
          </>}
        </div>
        {!clan?.sangre_debil && <div>
          <label><span className="etiqueta">Tipo de Depredador</span><select className="campo text-lg font-bold" value={d.depredador} onChange={(e) => editar('depredador', e.target.value)}>
            <option value="">Elige cómo cazas</option>{Object.values(cat.depredador).map((c) => <option key={c.id} value={c.id} disabled={c.clanes_vetados?.includes(d.clan)}>{c.nombre}{c.homebrew && ' (homebrew)'}</option>)}</select></label>
          {dep && <><p className="mt-1.5 text-[15px]">{dep.resumen}</p><Elecciones origen="depredador" fuente={dep} pj={pj} editar={editar} /><Otorga pj={pj} nombre={dep.nombre} /></>}
        </div>}
      </div>}

      <Seccion titulo="Estado">
        <div className="space-y-2">
          {vampiro && <div className="flex items-center justify-between"><strong>Ansia</strong>{gm ? <Paso etiqueta="Ansia" valor={d.ansia} max={5} alCambiar={(v) => editar('ansia', v)} /> : <Gotas ansia={d.ansia} />}</div>}
          {['salud', 'voluntad'].map((r) => (
            <div key={r}><div className="flex items-center justify-between"><strong>{r === 'salud' ? 'Salud' : 'Voluntad'}</strong><Casillas {...d[r]} max={k[r].max} /></div>
              {k[r].impedido && <p className="text-sm font-bold text-sangre">Impedido: −2 dados {r === 'salud' ? 'a lo físico' : 'a lo social y mental'}.</p>}
              <div className="mt-1 flex flex-wrap items-center justify-end gap-x-4 gap-y-1 text-sm">{[['sup', 'Superficial'], ['agr', 'Agravado']].map(([t, n]) => <span key={t} className="flex items-center gap-2">{n}<Paso etiqueta={`${n} de ${r}`} valor={d[r][t]} max={d[r][t] + k[r].libre} alCambiar={(v) => editar(r, (h) => ({ ...h[r], [t]: v }))} /></span>)}</div></div>))}
          <div className="flex items-center justify-between"><strong>Humanidad</strong><Puntos etiqueta="Humanidad" valor={k.humanidad} base={d.humanidad} max={10} alCambiar={(v) => editar('humanidad', v)} /></div>
          <div className="flex items-center justify-between"><strong>Máculas</strong><Paso etiqueta="Máculas" valor={d.maculas} max={10} alCambiar={(v) => editar('maculas', v)} /></div>
          {k.abrumado && <p className="text-sm font-bold text-sangre">Abrumado por las Máculas: −2 dados a todo.</p>}
          {vampiro && <>
            <div className="flex items-center justify-between"><strong>Generación</strong><Paso etiqueta="Generación" valor={d.generacion} min={clan?.sangre_debil ? 14 : 4} max={clan?.sangre_debil || !clan ? 16 : 13} alCambiar={(v) => editar('generacion', v)} /></div>
            <div className="flex items-center justify-between"><strong>Potencia de Sangre</strong><span className="flex items-center gap-2">{k.potencia !== d.potencia && <span className="text-sm text-sangre">queda en {k.potencia}</span>}<Paso etiqueta="Potencia de Sangre" valor={d.potencia} max={10} alCambiar={(v) => editar('potencia', v)} /></span></div>
            <p className="text-sm text-tinta-2">Arrebato +{k.sangre.arrebato}, repara {k.sangre.repara}, Disciplinas +{k.sangre.bono}, Severidad {k.sangre.severidad}.</p>
            {d.resonancia.tipo && <div className="flex items-center justify-between"><span>Resonancia {cat.resonancias[d.resonancia.tipo].toLowerCase()}{d.resonancia.intensa && ', intensa'}</span><button className="boton-papel" onClick={() => editar('resonancia', { tipo: '', intensa: false })}>Quitar</button></div>}
            {d.letargo && gm && <button className="boton-papel" onClick={() => editar('letargo', false)}>Sacar del Letargo</button>}
          </>}
        </div>
      </Seccion>

      <Seccion titulo="Atributos">
        <div className="grid gap-x-6 gap-y-3 @lg:grid-cols-3">{Object.entries(CATEGORIAS).map(([c, n]) => <div key={c}><h4 className="etiqueta">{n}</h4>
          {Object.entries(cat.atributos).filter(([, a]) => a.categoria === c).map(([id, a]) => <div key={id} className="flex items-center justify-between @lg:flex-wrap"><span>{a.nombre}</span><Puntos etiqueta={a.nombre} valor={d.atributos[id]} min={1} alCambiar={(v) => editar('atributos.' + id, v)} /></div>)}</div>)}</div>
      </Seccion>

      <Seccion titulo="Habilidades">
        <div className="grid gap-x-6 gap-y-3 @lg:grid-cols-3">{Object.entries(CATEGORIAS).map(([c, n]) => <div key={c}><h4 className="etiqueta">{n}</h4>
          {Object.entries(cat.habilidades).filter(([, a]) => a.categoria === c).map(([id, a]) => {
            const e = k.especialidades.filter((x) => x.habilidad === id)
            return <div key={id} className="flex items-center justify-between @lg:flex-wrap"><span className="min-w-0">{a.nombre}{e.length > 0 && <span className="block text-sm text-tinta-2">{e.map((x) => x.nombre).join(', ')}</span>}</span>
              <Puntos etiqueta={a.nombre} valor={k.habilidades[id]} base={Math.min(d.habilidades[id], k.habilidades[id])} alCambiar={(v) => editar('habilidades.' + id, v)} /></div>
          })}</div>)}</div>
        <h4 className="mt-4 font-bold">Especialidades</h4>
        <ul>{k.especialidades.map((e) => {
          const i = e.origen ? -1 : nEsp++
          return <li key={(e.origen || 'p') + e.habilidad + e.nombre + i} className="flex min-h-10 items-center justify-between gap-2"><span>{cat.habilidades[e.habilidad].nombre}: {e.nombre}</span>{e.origen ? <Automatico origen={e.origen} /> : <button className="px-2 text-xl" aria-label={`Quitar ${e.nombre}`} onClick={() => quitar('especialidades', i)}>×</button>}</li>
        })}</ul>
        <form className="mt-1 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); if (esp.nombre.trim()) { editar('especialidades', (h) => [...h.especialidades, esp]); setEsp({ ...esp, nombre: '' }) } }}>
          <select aria-label="Habilidad" className="campo w-auto flex-1" value={esp.habilidad} onChange={(e) => setEsp({ ...esp, habilidad: e.target.value })}>{Object.entries(cat.habilidades).map(([id, a]) => <option key={id} value={id}>{a.nombre}</option>)}</select>
          <input aria-label="Nueva Especialidad" className="campo w-auto min-w-0 flex-1" placeholder="Especialidad" maxLength={60} value={esp.nombre} onChange={(e) => setEsp({ ...esp, nombre: e.target.value })} /><button className="boton-papel">Añadir</button></form>
      </Seccion>

      {vampiro && <Seccion titulo="Disciplinas y Poderes">
        {Object.entries(k.disciplinas).map(([id, x]) => (
          <div key={id} className="mb-3">
            <div className="flex items-center justify-between gap-2"><strong style={{ color: arte(id)[0] }}>{x.nombre}</strong><Puntos etiqueta={x.nombre} valor={x.total} base={Math.min(d.disciplinas[id] || 0, x.total)} alCambiar={(v) => editar('disciplinas.' + id, v)} /></div>
            <p className="text-sm text-tinta-2">{x.partes.map((p) => `${p.origen} ${p.puntos}`).join(' + ')}</p>
            <div className="mt-1 flex flex-wrap gap-1.5">{d.poderes.map((p) => cat.poder[p]).filter((p) => p?.disciplina === id).map((p) => <button key={p.id} title={k.bloqueados[p.id]} onClick={() => abrirCarta(p)} className={`min-h-9 rounded-md px-2.5 text-[15px] font-bold text-white ${k.bloqueados[p.id] ? 'line-through opacity-50' : ''}`} style={{ background: arte(id)[0] }}>{p.nombre}</button>)}</div>
          </div>))}
        {Object.entries(k.bloqueados).map(([p, m]) => <p key={p} className="text-sm text-sangre">{m}</p>)}
        <div className="flex flex-wrap gap-2"><button className="boton-sangre" onClick={() => setDialogo('poderes')}>Elegir Poderes</button>
          <select aria-label="Añadir una Disciplina con experiencia" className="campo w-auto min-w-0 flex-1" value="" onChange={(e) => editar('disciplinas.' + e.target.value, 1)}><option value="">Otra Disciplina (experiencia)</option>{Object.values(cat.disciplina).filter((x) => !k.disciplinas[x.id]).map((x) => <option key={x.id} value={x.id}>{x.nombre}</option>)}</select></div>
      </Seccion>}

      <Seccion titulo="Ventajas y Defectos">
        <ul className="divide-y divide-hueso-3/60">{k.ventajas.map((v) => {
          const i = v.origen ? -1 : nVen++, x = cat.ventaja[v.id]
          return <li key={(v.origen || 'p') + v.id + i + v.nota} className="py-2"><div className="flex items-center justify-between gap-2"><span><strong>{x?.nombre || 'Contenido retirado'} {v.puntos}</strong> <span className="text-sm text-tinta-2">{CLASES[x?.clase]}{v.nota && v.origen && `: ${v.nota}`}</span></span>
            {v.origen ? <Automatico origen={v.origen} /> : <button className="px-2 text-xl" aria-label={`Quitar ${x?.nombre}`} onClick={() => quitar('ventajas', i)}>×</button>}</div>
            <p className="text-[15px] text-tinta-2">{x?.resumen}</p>
            {!v.origen && <div className="mt-1"><Texto aria-label={`Detalle de ${x?.nombre}`} placeholder="Detalle (quién, dónde…)" maxLength={120} valor={v.nota} alGuardar={(n) => editar('ventajas', (h) => h.ventajas.map((y, j) => (j === i ? { ...y, nota: n } : y)))} /></div>}</li>
        })}</ul>
        <button className="boton-papel mt-2" onClick={() => setDialogo('ventaja')}>Añadir Ventaja o Defecto</button>
      </Seccion>

      <Seccion titulo="Historia" abierta={false}>
        <div className="space-y-3">
          {[['concepto', 'Concepto', 120], ['ambicion', 'Ambición', 200], ['deseo', 'Deseo', 200], ...(vampiro ? [['sire', 'Sire', 80]] : [])].map(([c, n, m]) => <label key={c} className="block"><span className="etiqueta">{n}</span><Texto valor={d[c]} maxLength={m} alGuardar={(v) => editar(c, v)} /></label>)}
          <div><span className="etiqueta">Convicciones y Piedras de Toque</span>
            {d.convicciones.map((x, i) => <div key={i} className="mb-2 flex items-center gap-2"><div className="flex-1 space-y-1">
              <Texto aria-label="Convicción" placeholder="Convicción" maxLength={200} valor={x.conviccion} alGuardar={(v) => editar('convicciones', (h) => h.convicciones.map((y, j) => (j === i ? { ...y, conviccion: v } : y)))} />
              <Texto aria-label="Piedra de Toque" placeholder="Piedra de Toque" maxLength={120} valor={x.piedra} alGuardar={(v) => editar('convicciones', (h) => h.convicciones.map((y, j) => (j === i ? { ...y, piedra: v } : y)))} /></div>
              <button className="px-2 text-xl" aria-label="Quitar Convicción" onClick={() => quitar('convicciones', i)}>×</button></div>)}
            {d.convicciones.length < 5 && <button className="boton-papel" onClick={() => editar('convicciones', (h) => [...h.convicciones, { conviccion: '', piedra: '' }])}>Añadir Convicción</button>}</div>
          <label className="block"><span className="etiqueta">Notas</span><Texto area valor={d.notas} maxLength={6000} alGuardar={(v) => editar('notas', v)} /></label>
          <div className="flex items-center justify-between"><strong>Puntos de experiencia</strong><Paso etiqueta="experiencia" valor={d.px} max={9999} alCambiar={(v) => editar('px', v)} /></div>
        </div>
      </Seccion>
      <div className="border-t border-hueso-3 pt-4"><Borrar texto="Borrar personaje" alConfirmar={() => hacer('personaje.borrar', { personaje: pj.id }).catch(() => {})} /></div>

      {dialogo === 'poderes' && <ElegirPoderes pj={pj} editar={editar} alCerrar={() => setDialogo(null)} />}
      {dialogo === 'ventaja' && <AnadirVentaja pj={pj} editar={editar} alCerrar={() => setDialogo(null)} />}
    </div>
  )
}
