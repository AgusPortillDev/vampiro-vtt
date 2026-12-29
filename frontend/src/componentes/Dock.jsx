import { useDroppable } from '@dnd-kit/core'
import { useState } from 'react'
import { CartaArrastrable, Carta, arte } from './Carta.jsx'
import { DialogoAlimentar, DialogoSangre, DialogoTirar } from './dialogos.jsx'
import { Casillas, Dialogo, Gotas, useMesa } from './ui.jsx'

/** Franja inferior: constantes del personaje, cartas en juego, mano y mazo. */
export default function Dock({ pj, mios, alCambiarPj, abrirCarta }) {
  const { catalogo: cat, hacer } = useMesa()
  const [dialogo, setDialogo] = useState(null)
  const mano = useDroppable({ id: 'mano' })
  const mazo = useDroppable({ id: 'mazo' })
  if (!pj) return <div className="border-t border-noche-3 bg-noche-2 p-4 text-center text-niebla">Crea un personaje en la pestaña Mesa para tener tu mano de cartas.</div>

  const { datos: d, calculado: k } = pj
  const cartas = (z) => pj.mazo[z].map((id) => cat.poder[id]).filter(Boolean)
  const vampiro = d.tipo === 'vampiro'
  const enMano = cartas('mano')
  const act = cartas('activas')
  const cerrar = () => setDialogo(null)

  return (
    <div className="relative z-10 border-t border-noche-3 bg-noche-2 lg:grid lg:grid-cols-[290px_1fr_auto]">
      <section className="flex flex-wrap items-center gap-x-4 gap-y-1.5 px-3 pt-2 lg:flex-col lg:items-stretch lg:p-3" aria-label="Estado del personaje">
        <div className="flex min-w-0 flex-1 items-center justify-between gap-2 lg:flex-none">
          <select aria-label="Personaje" className="min-h-9 min-w-0 flex-1 truncate rounded-md bg-noche-3 px-2 font-bold" value={pj.id} onChange={(e) => alCambiarPj(+e.target.value)}>
            {mios.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}</select>
          {vampiro && <Gotas ansia={d.ansia} clase="size-6 lg:size-7" />}
        </div>
        <div className="flex w-full flex-wrap gap-x-5 gap-y-1 text-sm text-niebla lg:flex-col">
          <span className="flex items-center gap-2 lg:justify-between">Salud <Casillas {...d.salud} max={k.salud.max} oscuro /></span>
          <span className="flex items-center gap-2 lg:justify-between">Voluntad <Casillas {...d.voluntad} max={k.voluntad.max} oscuro /></span>
        </div>
        <div className="flex w-full gap-2">
          <button className="boton-sangre flex-1" onClick={() => setDialogo('tirar')}>Tirar</button>
          {vampiro && <button className="boton-noche" onClick={() => setDialogo('alimentar')}>Beber</button>}
          <button className="boton-noche" onClick={() => setDialogo('sangre')}>{vampiro ? 'Sangre' : 'Daño'}</button>
        </div>
      </section>

      <div className="min-w-0">
        {(d.frenesi || d.compulsion || d.letargo) && <div className="flex flex-wrap items-center gap-x-4 gap-y-1 px-3 pt-2 text-[15px]" role="status">
          {d.letargo && <strong className="text-sangre-2">En Letargo</strong>}
          {d.frenesi && (d.frenesi.activo ? <strong className="text-sangre-2">En Frenesí de {d.frenesi.tipo}</strong>
            : <span className="flex flex-wrap items-center gap-2"><strong className="text-sangre-2">Prueba de Frenesí de {d.frenesi.tipo}, dificultad {d.frenesi.dificultad}</strong>
              <button className="boton-sangre min-h-9" onClick={() => hacer('frenesi.resolver', { personaje: pj.id }).catch(() => {})}>Resistir</button>
              <button className="boton-noche min-h-9" onClick={() => hacer('frenesi.resolver', { personaje: pj.id, cabalgar: true }).catch(() => {})}>Cabalgar la ola</button></span>)}
          {d.compulsion && <span className="flex flex-wrap items-center gap-2"><span><strong>Compulsión, {d.compulsion.nombre}:</strong> <span className="text-niebla">{d.compulsion.texto}</span></span>
            <button className="min-h-9 font-bold underline underline-offset-4" onClick={() => hacer('personaje.editar', { personaje: pj.id, campo: 'compulsion', valor: null }).catch(() => {})}>Superada</button></span>}
        </div>}
        {act.length > 0 && <div className="sin-barra flex items-center gap-1.5 overflow-x-auto px-3 pt-2" aria-label="En juego">
          <span className="shrink-0 text-sm text-niebla">En juego</span>
          {act.map((p) => <button key={p.id} onClick={() => abrirCarta(p)} className="flex min-h-8 shrink-0 items-center gap-1.5 rounded-md px-2 text-sm font-bold text-white" style={{ background: arte(p.disciplina)[0] }}>
            <svg viewBox="0 0 24 24" fill="currentColor" className="size-4">{arte(p.disciplina)[1]}</svg>{p.nombre}</button>)}
        </div>}
        <div ref={mano.setNodeRef} className={`sin-barra flex min-h-[132px] items-end gap-2 overflow-x-auto overflow-y-hidden px-3 pt-3 max-lg:h-[134px] max-lg:items-start lg:min-h-[196px] lg:pb-3 ${mano.isOver ? 'bg-noche-3' : ''}`} aria-label="Mano">
          {enMano.map((p, i) => <CartaArrastrable key={p.id} poder={p} alAbrir={() => abrirCarta(p)} inclinar={(i % 3 - 1) * 1.2} />)}
          {!enMano.length && <p className="self-center py-6 text-niebla">{act.length + pj.mazo.reserva.length > 0 ? 'No te quedan cartas en la mano.' : vampiro ? 'Tu mano está vacía. Elige Poderes en la Hoja y aparecerán aquí como cartas.' : 'Los mortales no tienen Disciplinas.'}</p>}
        </div>
      </div>

      <button ref={mazo.setNodeRef} onClick={() => setDialogo('mazo')} aria-label={`Mazo: ${pj.mazo.reserva.length} cartas`}
        className={`absolute right-2 bottom-2 grid h-14 w-11 place-items-center rounded-md border-2 border-hueso/70 bg-sangre font-bold text-white shadow-lg lg:static lg:m-3 lg:h-auto lg:w-24 ${mazo.isOver ? 'ring-3 ring-hueso' : ''}`}>
        <span className="text-center leading-tight"><span className="hidden lg:block">Mazo</span><span className="text-xl">{pj.mazo.reserva.length}</span></span></button>

      {dialogo === 'tirar' && <DialogoTirar pj={pj} alCerrar={cerrar} />}
      {dialogo === 'alimentar' && <DialogoAlimentar pj={pj} alCerrar={cerrar} />}
      {dialogo === 'sangre' && <DialogoSangre pj={pj} alCerrar={cerrar} />}
      {dialogo === 'mazo' && <Dialogo titulo="Mazo" ancho="max-w-2xl" alCerrar={cerrar}>
        <p className="mb-4 text-tinta-2">Guarda aquí las cartas que no usas a menudo. Tócalas para devolverlas a la mano.</p>
        <div className="flex flex-wrap gap-3">{cartas('reserva').map((p) => <button key={p.id} onClick={() => hacer('carta.mover', { personaje: pj.id, carta: p.id, zona: 'mano' }).catch(() => {})}><Carta poder={p} /></button>)}
          {!pj.mazo.reserva.length && <p>El mazo está vacío: tienes todas tus cartas en la mano o en juego.</p>}</div>
      </Dialogo>}
    </div>
  )
}
