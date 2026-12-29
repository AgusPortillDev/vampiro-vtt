import { createContext, useContext, useEffect, useRef, useState } from 'react'

export const MesaCtx = createContext(null)
export const useMesa = () => useContext(MesaCtx)

export function Dialogo({ titulo, alCerrar, children, ancho = 'max-w-md' }) {
  const caja = useRef(null)
  useEffect(() => { caja.current.showModal() }, [])
  return (
    <dialog ref={caja} onClose={alCerrar} onClick={(e) => e.target === caja.current && caja.current.close()}
      className={`papel m-auto max-h-[92dvh] w-[calc(100%-1.5rem)] ${ancho} rounded-lg p-0 backdrop:bg-black/65`}>
      <div className="p-5">
        <div className="mb-4 flex items-start justify-between gap-3">
          <h2 className="text-2xl font-extrabold leading-tight">{titulo}</h2>
          <button type="button" aria-label="Cerrar" className="-mt-1 -mr-1 grid size-10 shrink-0 place-items-center rounded-md text-2xl hover:bg-hueso-2" onClick={() => caja.current.close()}>×</button>
        </div>
        {children}
      </div>
    </dialog>
  )
}

export function Paso({ valor, min = 0, max = 99, alCambiar, etiqueta }) {
  const b = 'grid size-10 place-items-center text-xl font-bold hover:bg-hueso-2 disabled:hover:bg-transparent'
  return (
    <div className="inline-flex items-center rounded-md border border-hueso-3">
      <button type="button" className={b} aria-label={`Restar ${etiqueta}`} disabled={valor <= min} onClick={() => alCambiar(valor - 1)}>−</button>
      <output className="min-w-8 text-center font-bold tabular-nums">{valor}</output>
      <button type="button" className={b} aria-label={`Sumar ${etiqueta}`} disabled={valor >= max} onClick={() => alCambiar(valor + 1)}>+</button>
    </div>
  )
}

export function Puntos({ valor, base = valor, max = 5, min = 0, alCambiar, etiqueta }) {
  // `valor` incluye lo automático; tocar un punto cambia solo la parte propia (`base`)
  const extra = valor - base
  return (
    <span className="inline-flex" role="group" aria-label={`${etiqueta}: ${valor}`}>
      {Array.from({ length: max }, (_, i) => {
        const n = i + 1
        const punto = <span className={`block size-3.5 rounded-full border-[1.5px] ${n <= valor ? (n > base ? 'border-sangre bg-sangre' : 'border-tinta bg-tinta') : 'border-tinta-2'}`} />
        if (!alCambiar) return <span key={n} className="p-0.5">{punto}</span>
        return <button key={n} type="button" aria-label={`${etiqueta} ${n}`} className="px-[3px] py-2"
          onClick={() => alCambiar(Math.max(min, n === valor ? base - 1 : Math.min(max, n - extra)))}>{punto}</button>
      })}
    </span>
  )
}

export function Casillas({ sup, agr, max, oscuro }) {
  const borde = oscuro ? 'border-niebla' : 'border-tinta-2'
  return (
    <span className="inline-flex flex-wrap gap-[3px]" role="img" aria-label={`${sup} superficial y ${agr} agravado de ${max}`}>
      {Array.from({ length: max }, (_, i) => (
        <svg key={i} viewBox="0 0 12 12" className={`size-3.5 border ${borde} ${i < agr ? 'bg-sangre text-white' : oscuro ? 'text-hueso' : 'text-tinta'}`} stroke="currentColor" strokeWidth="1.8">
          {i < agr + sup && <path d="M1.500 10.500 10.500 1.500" />}{i < agr && <path d="M1.500 1.500l9 9" />}
        </svg>
      ))}
    </span>
  )
}

export function Gotas({ ansia, antes, clase = 'size-6' }) {
  return (
    <span className="inline-flex" role="img" aria-label={`Ansia ${ansia} de 5`}>
      {Array.from({ length: 5 }, (_, i) => (
        <svg key={i} viewBox="0 0 20 24" className={clase}>
          <path d="M10 2c4 6 6.500 9 6.500 13a6.500 6.500 0 0 1-13 0C3.500 11 6 8 10 2z" strokeWidth="1.6"
            className={i < ansia ? `fill-sangre stroke-sangre-2 ${antes !== undefined && i >= antes ? 'dado' : ''}` : 'fill-transparent stroke-niebla/60'} />
        </svg>
      ))}
    </span>
  )
}

/** Guarda al salir del campo, no en cada tecla. */
export function Texto({ valor, alGuardar, area, ...p }) {
  const [v, setV] = useState(valor)
  useEffect(() => setV(valor), [valor])
  const C = area ? 'textarea' : 'input'
  return <C className={`campo ${area ? 'min-h-28' : ''}`} value={v} onChange={(e) => setV(e.target.value)}
    onBlur={() => v !== valor && alGuardar(v)} {...p} />
}

/** Un botón que pide confirmación en su sitio antes de borrar algo. */
export function Borrar({ texto = 'Borrar', alConfirmar, clase = 'boton-papel' }) {
  const [seguro, setSeguro] = useState(false)
  useEffect(() => {
    if (!seguro) return
    const t = setTimeout(() => setSeguro(false), 4000)
    return () => clearTimeout(t)
  }, [seguro])
  return <button type="button" className={seguro ? 'boton-sangre' : clase} onClick={() => (seguro ? alConfirmar() : setSeguro(true))}>{seguro ? '¿Seguro?' : texto}</button>
}

export const hora = (iso) => new Date(iso).toLocaleString('es', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
