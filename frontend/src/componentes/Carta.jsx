import { useDraggable } from '@dnd-kit/core'
import { useMesa } from './ui.jsx'

// Color y emblema de cada Disciplina. Las homebrew usan el de reserva.
const ARTE = {
  animalismo: ['#75552a', <><ellipse cx="12" cy="15.500" rx="4.500" ry="3.700" /><ellipse cx="5.600" cy="11" rx="1.700" ry="2.300" /><ellipse cx="9.600" cy="7" rx="1.800" ry="2.500" /><ellipse cx="14.400" cy="7" rx="1.800" ry="2.500" /><ellipse cx="18.400" cy="11" rx="1.700" ry="2.300" /></>],
  auspex: ['#5a4a9a', <><path d="M2 12c3-5 6.500-7 10-7s7 2 10 7c-3 5-6.500 7-10 7s-7-2-10-7z" fill="none" stroke="currentColor" strokeWidth="1.8" /><circle cx="12" cy="12" r="3.600" /></>],
  celeridad: ['#b56a0c', <><path d="M13.500 2 6 13h5l-1.500 9L18 10.500h-5.200z" /></>],
  dominacion: ['#21416f', <><path d="M3 18 4.500 7l4.500 4L12 4l3 7 4.500-4L21 18z" /><path d="M4 19.500h16v1.800H4z" /></>],
  fortaleza: ['#565d66', <><path d="M12 2.500 20 5.500v6c0 5-3.300 8.300-8 10-4.700-1.700-8-5-8-10v-6z" /></>],
  hechiceria: ['#8f1230', <><circle cx="12" cy="12" r="9.500" fill="none" stroke="currentColor" strokeWidth="1.500" /><path d="M12 5.500c2.800 4 4.300 5.900 4.300 8.500a4.300 4.300 0 0 1-8.600 0c0-2.600 1.500-4.500 4.300-8.500z" /></>],
  ofuscacion: ['#2e2a38', <><path d="M12 2.500a9.500 9.500 0 1 0 9.500 9.500A7.500 7.500 0 0 1 12 2.500z" /></>],
  potencia: ['#9c3514', <><path d="m12 1.500 2.300 6.200 5.900-2.700-2.700 5.900 6 2.300-6 2.300 2.500 5.500-5.700-2.500L12 24l-2.300-5.500L4 21l2.500-5.500-6-2.300 6-2.300L3.800 5l5.900 2.700z" /></>],
  presencia: ['#a32a6e', <><path d="M12 21C5 15.500 2.500 12.300 2.500 8.700A4.900 4.900 0 0 1 12 6.600a4.900 4.900 0 0 1 9.500 2.100c0 3.600-2.500 6.800-9.500 12.300z" /></>],
  protean: ['#2c653c', <><path d="M5 2c1 7 1 12-1.500 20C8 16 8.500 9 5 2zM12 1.500c1.500 7.500 1 13-1.500 21 5-6.500 5.500-14 1.500-21zM19 2c1 7 0 12-2.500 19C21.500 15.500 22 8.500 19 2z" /></>],
  alquimia: ['#17706e', <><path d="M9 2h6v1.800h-1V9l5.500 9.500c.9 1.600-.1 3.500-2 3.500h-11c-1.900 0-2.900-1.900-2-3.500L10 9V3.800H9z" /></>],
}
const RESERVA = ['#4a4a52', <><path d="M12 2.500 14.800 9l7 .6-5.300 4.600 1.600 6.800L12 17.400 5.900 21l1.600-6.800L2.200 9.600l7-.6z" /></>]
export const arte = (disciplina) => ARTE[disciplina] || RESERVA

export const textoCoste = ({ min, max }) => (max === 0 ? 'Gratis' : min === max ? `${min} ${min === 1 ? 'control' : 'controles'}` : `${min} a ${max} controles`)

export function Coste({ coste, clase = 'size-4' }) {
  if (!coste.max) return <span className="text-[13px] font-bold">Gratis</span>
  return (
    <span className="inline-flex items-center" title={textoCoste(coste)} aria-label={textoCoste(coste)}>
      {Array.from({ length: Math.min(3, Math.max(1, coste.min)) }, (_, i) => (
        <svg key={i} viewBox="0 0 20 24" className={clase} fill={coste.min ? '#b01c34' : 'none'} stroke="#b01c34" strokeWidth="2"><path d="M10 2c4 6 6.500 9 6.500 13a6.500 6.500 0 0 1-13 0C3.500 11 6 8 10 2z" /></svg>
      ))}
      {coste.max > coste.min && <span className="text-xs font-bold">+</span>}
    </span>
  )
}

export function Carta({ poder, clase = '' }) {
  const { catalogo } = useMesa()
  const [color, emblema] = arte(poder.disciplina)
  return (
    <div className={`flex h-[172px] w-[122px] flex-col overflow-hidden rounded-lg border-[3px] bg-hueso text-left text-tinta shadow-lg select-none ${clase}`} style={{ borderColor: color }}>
      <div className="relative h-[54px] shrink-0 overflow-hidden text-white" style={{ background: color }}>
        <svg viewBox="0 0 24 24" fill="currentColor" className="absolute -right-2 -bottom-3 size-[72px] opacity-30">{emblema}</svg>
        <span className="absolute top-1 left-1.5 text-[11px] font-bold">{poder.homebrew ? 'Homebrew' : { ritual: 'Ritual', formula: 'Fórmula' }[poder.tipo] || catalogo.disciplina[poder.disciplina]?.nombre}</span>
        <span className="absolute bottom-1 left-1.5 flex gap-[3px]" aria-label={`Nivel ${poder.nivel}`}>
          {Array.from({ length: poder.nivel }, (_, i) => <i key={i} className="size-2 rounded-full bg-white" />)}
        </span>
        <span className="absolute right-1 bottom-1 flex h-5 items-center rounded-full bg-hueso px-1.5 text-tinta"><Coste coste={poder.coste} clase="size-3.5" /></span>
      </div>
      <div className="flex min-h-0 flex-1 flex-col px-1.5 pt-1 pb-1">
        <strong className="line-clamp-2 text-[15px] leading-[1.05] font-extrabold">{poder.nombre}</strong>
        <p className="mt-0.5 line-clamp-3 text-[11.5px] leading-[1.15] text-tinta-2">{poder.resumen}</p>
        <span className="mt-auto truncate text-[11px] text-tinta-2">{poder.duracion.texto}</span>
      </div>
    </div>
  )
}

export function CartaArrastrable({ poder, alAbrir, inclinar = 0 }) {
  const { setNodeRef, listeners, isDragging } = useDraggable({ id: 'carta:' + poder.id, data: { carta: poder.id } })
  return (
    <button ref={setNodeRef} {...listeners} type="button" onClick={alAbrir} aria-label={`${poder.nombre}: ver y usar`}
      style={{ rotate: `${inclinar}deg` }}
      className={`shrink-0 touch-manipulation rounded-lg transition-transform hover:-translate-y-2 focus-visible:-translate-y-2 ${isDragging ? 'opacity-25' : ''}`}>
      <Carta poder={poder} />
    </button>
  )
}
