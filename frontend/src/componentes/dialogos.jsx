import { useState } from 'react'
import { Coste, textoCoste } from './Carta.jsx'
import { Borrar, Dialogo, Paso, useMesa } from './ui.jsx'

const Marca = ({ children, ...p }) => <label className="flex min-h-10 items-center gap-2.5"><input type="checkbox" className="size-5 accent-sangre" {...p} />{children}</label>
const Fila = ({ nombre, children, nota }) => <div className="flex items-center justify-between gap-3"><span><span className="font-bold">{nombre}</span>{nota && <span className="block text-sm text-tinta-2">{nota}</span>}</span>{children}</div>

export const nombreRasgo = (cat, r) => r.split('|').map((x) => cat.atributos[x]?.nombre || cat.habilidades[x]?.nombre || cat.disciplina[x]?.nombre || x).join(' o ')
export const valorRasgo = (p, r) => Math.max(...r.split('|').map((x) => p.datos.atributos[x] ?? p.calculado.habilidades[x] ?? p.calculado.disciplinas[x]?.total ?? 0))

/** Detalle de una carta y todo lo que hace falta para usarla. */
export function UsarCarta({ poder, pj, ficha, alCerrar }) {
  const { catalogo: cat, tablero, hacer, gm } = useMesa()
  const [d, setD] = useState({ coste: poder.coste.min, ficha: ficha?.id ?? '', dificultad: poder.dificultad > 0 ? poder.dificultad : 2, modificador: 0, reserva_rival: 4, secreto: false, sin_tirada: false, gastar_voluntad: false })
  const c = (k, v) => setD((x) => ({ ...x, [k]: v }))
  const zona = ['mano', 'activas', 'reserva'].find((z) => pj.mazo[z].includes(poder.id))
  const pasiva = poder.duracion.tipo === 'pasiva'
  const tira = poder.reserva.length > 0
  const usable = zona === 'mano' || (zona === 'activas' && pasiva && (tira || poder.coste.max > 0))
  const objetivos = tablero.fichas.filter((f) => f.personaje !== pj.id || f.personaje === null)
  const elegida = tablero.fichas.find((f) => f.id === d.ficha)
  const mover = (z) => hacer('carta.mover', { personaje: pj.id, carta: poder.id, zona: z }).then(alCerrar, () => {})
  const usar = () => hacer('carta.usar', { personaje: pj.id, carta: poder.id, ...d, ficha: d.ficha || null, dificultad: tira && !poder.contra.length && poder.dificultad !== '2+potencia' ? d.dificultad : undefined }).then(alCerrar, () => {})
  const bono = pj.calculado.sangre.bono
  const amalgama = Object.entries(poder.amalgama)

  return (
    <Dialogo titulo={poder.nombre} alCerrar={alCerrar}>
      <p className="-mt-3 mb-3 text-tinta-2">{cat.disciplina[poder.disciplina]?.nombre} {poder.nivel}{amalgama.length > 0 && `, Amalgama con ${amalgama.map(([k, n]) => `${cat.disciplina[k]?.nombre} ${n}`).join(' y ')}`}{poder.pagina && `. Manual, pág. ${poder.pagina}`}</p>
      <p className="text-lg">{poder.resumen}</p>
      {poder.ingredientes && <p className="mt-1 text-tinta-2">Ingredientes: {poder.ingredientes}.</p>}
      <dl className="my-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 border-y border-hueso-3 py-3">
        <dt className="text-tinta-2">Coste</dt><dd className="flex flex-wrap items-center gap-x-2"><Coste coste={poder.coste} />{poder.coste.max > 0 && <span>{textoCoste(poder.coste)}</span>}{poder.coste.nota && <span className="text-sm text-tinta-2">{poder.coste.nota}</span>}</dd>
        <dt className="text-tinta-2">Duración</dt><dd>{poder.duracion.texto}</dd>
        {tira && <><dt className="text-tinta-2">Tirada</dt><dd>{poder.reserva.map((r) => `${nombreRasgo(cat, r)} ${valorRasgo(pj, r)}`).join(' + ')}{bono > 0 && ` + Sangre ${bono}`}{poder.contra.length > 0 && <span className="block text-tinta-2">contra {poder.contra.map((r) => nombreRasgo(cat, r)).join(' + ')}</span>}</dd></>}
      </dl>
      {usable && (
        <div className="space-y-3">
          {tira && poder.contra.length > 0 && <label className="block"><span className="etiqueta">Objetivo</span>
            <select className="campo" value={d.ficha} onChange={(e) => c('ficha', e.target.value ? +e.target.value : '')}>
              <option value="">Sin ficha: elijo sus dados</option>{objetivos.map((f) => <option key={f.id} value={f.id}>{f.nombre}</option>)}
            </select></label>}
          {poder.coste.max > poder.coste.min && <Fila nombre="Controles de Enardecimiento"><Paso etiqueta="controles" valor={d.coste} min={poder.coste.min} max={poder.coste.max} alCambiar={(v) => c('coste', v)} /></Fila>}
          {tira && !d.sin_tirada && <>
            {poder.contra.length > 0
              ? <Fila nombre="Dados del oponente" nota={elegida ? 'Solo se usan si la ficha no tiene hoja' : ''}><Paso etiqueta="dados del oponente" valor={d.reserva_rival} min={1} max={30} alCambiar={(v) => c('reserva_rival', v)} /></Fila>
              : poder.dificultad === '2+potencia' ? <Fila nombre="Dificultad"><strong>{2 + pj.calculado.potencia}</strong></Fila>
                : <Fila nombre="Dificultad"><Paso etiqueta="dificultad" valor={d.dificultad} min={1} max={15} alCambiar={(v) => c('dificultad', v)} /></Fila>}
            <Fila nombre="Modificador"><Paso etiqueta="modificador" valor={d.modificador} min={-15} max={15} alCambiar={(v) => c('modificador', v)} /></Fila>
          </>}
          <div>
            {poder.coste.voluntad_opcional > 0 && <Marca checked={d.gastar_voluntad} onChange={(e) => c('gastar_voluntad', e.target.checked)}>Gastar {poder.coste.voluntad_opcional} de Voluntad (vampiro no voluntario)</Marca>}
            {tira && <Marca checked={d.sin_tirada} onChange={(e) => c('sin_tirada', e.target.checked)}>No hace falta tirar</Marca>}
            <Marca checked={d.secreto} onChange={(e) => c('secreto', e.target.checked)}>{gm ? 'En secreto' : 'Solo lo ve el Narrador'}</Marca>
          </div>
          {pj.datos.ansia >= 5 && d.coste > 0 && <p className="font-bold text-sangre">Con Ansia 5 no puedes pagar este coste. Aliméntate antes.</p>}
          <button className="boton-sangre w-full text-lg" disabled={pj.datos.ansia >= 5 && d.coste > 0} onClick={usar}>Usar{d.coste > 0 && ` y hacer ${d.coste} ${d.coste === 1 ? 'control' : 'controles'}`}</button>
        </div>
      )}
      <div className="mt-3 flex flex-wrap gap-2 empty:hidden">
        {zona === 'mano' && <button className="boton-papel flex-1" onClick={() => mover('reserva')}>Guardar en el mazo</button>}
        {zona === 'reserva' && <button className="boton-sangre flex-1" onClick={() => mover('mano')}>Llevar a la mano</button>}
        {zona === 'activas' && !pasiva && <button className="boton-sangre flex-1" onClick={() => mover('mano')}>Terminar efecto</button>}
        {zona === 'activas' && pasiva && !usable && <p className="text-tinta-2">Es un Poder pasivo: siempre está en juego.</p>}
      </div>
    </Dialogo>
  )
}

export function DialogoTirar({ pj, alCerrar }) {
  const { catalogo: cat, hacer, gm } = useMesa()
  const [d, setD] = useState({ a: 'destreza', b: 'atletismo', especialidad: '', dificultad: 2, modificador: 0, arrebato: false, compulsion: !!pj.datos.compulsion, secreto: gm && !pj.dueno, titulo: '' })
  const c = (k, v) => setD((x) => ({ ...x, [k]: v, ...(k === 'b' ? { especialidad: '' } : {}) }))
  const esps = pj.calculado.especialidades.filter((e) => e.habilidad === d.b)
  const vampiro = pj.datos.tipo === 'vampiro'
  const arr = pj.calculado.sangre.arrebato
  const usaDisc = !!cat.disciplina[d.b]
  const total = Math.max(1, valorRasgo(pj, d.a) + (d.b ? valorRasgo(pj, d.b) : 0) + (d.especialidad ? 1 : 0) + d.modificador + (d.arrebato ? arr : 0) - (d.compulsion && pj.datos.compulsion ? 2 : 0) + (usaDisc ? pj.calculado.sangre.bono : 0))
  const tirar = (e) => {
    e.preventDefault()
    const { a, b, ...resto } = d
    hacer('tirar', { personaje: pj.id, rasgos: b ? [a, b] : [a], ...resto }).then(alCerrar, () => {})
  }
  const grupos = [['Habilidades', cat.habilidades, pj.calculado.habilidades], ['Atributos', cat.atributos, pj.datos.atributos]]
  return (
    <Dialogo titulo={`${pj.nombre} tira`} alCerrar={alCerrar}>
      <form className="space-y-3" onSubmit={tirar}>
        <div className="grid grid-cols-2 gap-3">
          <label><span className="etiqueta">Atributo</span><select className="campo" value={d.a} onChange={(e) => c('a', e.target.value)}>
            {Object.entries(cat.atributos).map(([k, v]) => <option key={k} value={k}>{v.nombre} {pj.datos.atributos[k]}</option>)}</select></label>
          <label><span className="etiqueta">Más</span><select className="campo" value={d.b} onChange={(e) => c('b', e.target.value)}>
            <option value="">Nada más</option>
            {grupos.map(([n, g, v]) => <optgroup key={n} label={n}>{Object.entries(g).map(([k, x]) => <option key={k} value={k}>{x.nombre} {v[k]}</option>)}</optgroup>)}
            {Object.keys(pj.calculado.disciplinas).length > 0 && <optgroup label="Disciplinas">{Object.entries(pj.calculado.disciplinas).map(([k, x]) => <option key={k} value={k}>{x.nombre} {x.total}</option>)}</optgroup>}
          </select></label>
        </div>
        {esps.length > 0 && <label className="block"><span className="etiqueta">Especialidad (+1)</span><select className="campo" value={d.especialidad} onChange={(e) => c('especialidad', e.target.value)}>
          <option value="">No se aplica</option>{esps.map((e, i) => <option key={i}>{e.nombre}</option>)}</select></label>}
        <Fila nombre="Dificultad"><Paso etiqueta="dificultad" valor={d.dificultad} min={1} max={15} alCambiar={(v) => c('dificultad', v)} /></Fila>
        <Fila nombre="Modificador"><Paso etiqueta="modificador" valor={d.modificador} min={-15} max={15} alCambiar={(v) => c('modificador', v)} /></Fila>
        <label className="block"><span className="etiqueta">Qué intentas (opcional)</span><input className="campo" maxLength={80} value={d.titulo} onChange={(e) => c('titulo', e.target.value)} /></label>
        <div>
          {vampiro && arr > 0 && <Marca checked={d.arrebato} disabled={pj.datos.ansia >= 5} onChange={(e) => c('arrebato', e.target.checked)}>Arrebato de Sangre: +{arr} {arr === 1 ? 'dado' : 'dados'} por un control</Marca>}
          {pj.datos.compulsion && <Marca checked={d.compulsion} onChange={(e) => c('compulsion', e.target.checked)}>Aplicar la Compulsión ({pj.datos.compulsion.nombre}, −2)</Marca>}
          <Marca checked={d.secreto} onChange={(e) => c('secreto', e.target.checked)}>{gm ? 'En secreto' : 'Solo lo ve el Narrador'}</Marca>
        </div>
        <button className="boton-sangre w-full text-lg">Tirar {total} {total === 1 ? 'dado' : 'dados'}{vampiro && pj.datos.ansia > 0 && `, ${Math.min(total, pj.datos.ansia)} de Ansia`}</button>
      </form>
    </Dialogo>
  )
}

export function DialogoAlimentar({ pj, alCerrar }) {
  const { catalogo: cat, hacer } = useMesa()
  const [d, setD] = useState({ fuente: 'humano', cantidad: 1, resonancia: '', intensa: false, fuera_preferencia: false })
  const c = (k, v) => setD((x) => ({ ...x, [k]: v }))
  const f = cat.fuentes.find((x) => x.id === d.fuente)
  const variable = ['humano_grave', 'vampiro'].includes(d.fuente)
  const enviar = (e) => {
    e.preventDefault()
    hacer('sangre.alimentar', { personaje: pj.id, ...d, cantidad: variable ? d.cantidad : null }).then(alCerrar, () => {})
  }
  return (
    <Dialogo titulo={`${pj.nombre} se alimenta`} alCerrar={alCerrar}>
      <form className="space-y-3" onSubmit={enviar}>
        <fieldset className="space-y-0.5">
          <legend className="etiqueta">Fuente</legend>
          {cat.fuentes.map((x) => (
            <label key={x.id} className={`flex min-h-10 items-center gap-2.5 rounded-md px-2.5 ${d.fuente === x.id ? 'bg-hueso-2' : ''}`}>
              <input type="radio" name="fuente" className="size-4 accent-sangre" checked={d.fuente === x.id} onChange={() => c('fuente', x.id)} />
              <span className="flex-1">{x.nombre} <span className="text-sm text-tinta-2">{x.nota}</span></span><strong>{['humano_grave', 'vampiro'].includes(x.id) ? '1+' : x.sacia}</strong>
            </label>))}
        </fieldset>
        {variable && <Fila nombre="Ansia que sacias"><Paso etiqueta="Ansia saciada" valor={d.cantidad} min={1} max={d.fuente === 'vampiro' ? 5 : 4} alCambiar={(v) => c('cantidad', v)} /></Fila>}
        {f.clase === 'humano' && <label className="block"><span className="etiqueta">Resonancia</span><select className="campo" value={d.resonancia} onChange={(e) => c('resonancia', e.target.value)}>
          <option value="">Sin definir</option>{Object.entries(cat.resonancias).filter(([k]) => k !== 'animal').map(([k, n]) => <option key={k} value={k}>{n}: {Object.values(cat.disciplina).filter((x) => x.resonancia === k).map((x) => x.nombre).join(', ')}</option>)}</select></label>}
        {(f.clase === 'animal' || (f.clase === 'humano' && d.resonancia)) && <Marca checked={d.intensa} onChange={(e) => c('intensa', e.target.checked)}>Intensa: +1 dado a esas Disciplinas</Marca>}
        {pj.datos.clan === 'ventrue' && ['humano', 'bolsa'].includes(f.clase) && <Marca checked={d.fuera_preferencia} onChange={(e) => c('fuera_preferencia', e.target.checked)}>No es de mi preferencia (−{pj.calculado.sangre.severidad} Voluntad)</Marca>}
        <p className="text-sm text-tinta-2">Tu Potencia de Sangre ({pj.calculado.potencia}) y tus Defectos se aplican solos.</p>
        <button className="boton-sangre w-full text-lg">Alimentarse</button>
      </form>
    </Dialogo>
  )
}

export function DialogoSangre({ pj, alCerrar }) {
  const { hacer, gm } = useMesa()
  const [dano, setDano] = useState({ registro: 'salud', tipo: 'sup', cantidad: 1 })
  const [fr, setFr] = useState({ tipo: 'furia', dificultad: 2 })
  const { datos: d, calculado: k } = pj
  const vampiro = d.tipo === 'vampiro'
  const don = (accion, datos = {}) => hacer(accion, { personaje: pj.id, ...datos }).then(alCerrar, () => {})
  const Don = ({ nombre, nota, desactivado, alUsar }) => (
    <button className="flex w-full items-center justify-between gap-3 border-b border-hueso-3 py-2.5 text-left enabled:hover:bg-hueso-2" disabled={desactivado} onClick={alUsar}><span><strong className="block">{nombre}</strong><span className="text-sm text-tinta-2">{nota}</span></span></button>)
  const lleno = d.ansia >= 5
  return (
    <Dialogo titulo={`Cuerpo y Sangre de ${pj.nombre}`} alCerrar={alCerrar}>
      <section className="mb-5 space-y-3">
        <h3 className="font-extrabold">Recibir daño</h3>
        <p className="text-sm text-tinta-2">El superficial se divide entre dos al marcarlo.</p>
        <div className="grid grid-cols-2 gap-2">
          <select aria-label="Registro" className="campo" value={dano.registro} onChange={(e) => setDano({ ...dano, registro: e.target.value })}><option value="salud">Salud</option><option value="voluntad">Voluntad</option></select>
          <select aria-label="Tipo de daño" className="campo" value={dano.tipo} onChange={(e) => setDano({ ...dano, tipo: e.target.value })}><option value="sup">Superficial</option><option value="agr">Agravado</option></select>
        </div>
        <div className="flex items-center justify-between gap-3"><Paso etiqueta="daño" valor={dano.cantidad} min={1} max={30} alCambiar={(v) => setDano({ ...dano, cantidad: v })} />
          <button className="boton-sangre" onClick={() => don('personaje.dano', dano)}>Marcar daño</button></div>
      </section>
      {vampiro && <section className="mb-5">
        <h3 className="mb-1 font-extrabold">Dones de la Sangre</h3>
        <Don nombre="Reparar daño superficial" nota={`Cura hasta ${k.sangre.repara} por un control`} desactivado={!d.salud.sup || lleno} alUsar={() => don('sangre.don', { don: 'reparar' })} />
        <Don nombre="Reparar daño agravado" nota="Cura 1 por tres controles, una vez por noche" desactivado={!d.salud.agr || lleno} alUsar={() => don('sangre.don', { don: 'reparar_agravado' })} />
        <Don nombre="Rubor de la Vida" nota={d.rubor ? 'Ya está activo esta noche' : 'Pareces humano esta noche por un control'} desactivado={d.rubor || lleno} alUsar={() => don('sangre.don', { don: 'rubor' })} />
        <Don nombre="Control de Enardecimiento" nota="Para cualquier otro uso de la Sangre" desactivado={lleno} alUsar={() => don('sangre.don', { don: 'control' })} />
        <Don nombre="Alzarse una nueva noche" nota="Un control al despertar y termina lo que quedara activo" desactivado={d.letargo} alUsar={() => don('sangre.alzarse')} />
        <Don nombre="Tirar una Compulsión" nota="Tras un fallo bestial" alUsar={() => don('compulsion.tirar')} />
        <Don nombre="Remordimiento" nota={d.maculas ? `Al final de la sesión, con ${d.maculas} ${d.maculas === 1 ? 'Mácula' : 'Máculas'}` : 'No tienes Máculas'} desactivado={!d.maculas} alUsar={() => don('remordimiento')} />
      </section>}
      {gm && vampiro && <section className="space-y-3">
        <h3 className="font-extrabold">Pedir una prueba de Frenesí</h3>
        <div className="flex items-center justify-between gap-3"><select aria-label="Tipo de Frenesí" className="campo" value={fr.tipo} onChange={(e) => setFr({ ...fr, tipo: e.target.value })}><option value="furia">Furia</option><option value="hambre">Hambre</option><option value="terror">Terror</option></select>
          <Paso etiqueta="dificultad" valor={fr.dificultad} min={1} max={10} alCambiar={(v) => setFr({ ...fr, dificultad: v })} /></div>
        <button className="boton-papel w-full" onClick={() => don('frenesi.provocar', fr)}>Pedir prueba</button>
      </section>}
    </Dialogo>
  )
}

export { Borrar, Fila, Marca }
