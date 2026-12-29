import { useEffect, useImperativeHandle, useRef, useState } from 'react'
import { Circle, Group, Image as Imagen, Layer, Rect, Shape, Stage, Text } from 'react-konva'
import { useMesa } from './ui.jsx'

const iniciales = (n) => n.split(/\s+/).slice(0, 2).map((p) => p[0]).join('').toUpperCase()

function useImagen(url) {
  const [img, setImg] = useState(null)
  useEffect(() => {
    setImg(null)
    if (!url) return
    const i = new window.Image()
    i.onload = () => setImg(i)
    i.src = url
    return () => { i.onload = null }
  }, [url])
  return img
}

export default function Tablero({ ref, elegida, alElegir }) {
  const { tablero, hacer, arrastrar, presentes } = useMesa()
  const mapa = tablero.mapas.find((m) => m.id === tablero.activo)
  const img = useImagen(mapa?.imagen)
  const caja = useRef(null)
  const stage = useRef(null)
  const [tam, setTam] = useState({ w: 0, h: 0 })
  const [vista, setVista] = useState({ x: 0, y: 0, k: 1 })
  const pellizco = useRef(null)
  const ultimoEnvio = useRef(0)
  const movida = useRef(false) // el usuario ya eligió su encuadre

  useEffect(() => {
    const o = new ResizeObserver(([e]) => setTam({ w: e.contentRect.width, h: e.contentRect.height }))
    o.observe(caja.current)
    return () => o.disconnect()
  }, [])

  const encajar = () => {
    if (!mapa || !tam.w) return
    movida.current = false
    // En vertical se llena el alto útil: un mapa entero en miniatura no se puede tocar
    const k = Math.min(1.2, Math.max(Math.min(tam.w / mapa.ancho, tam.h / mapa.alto) * 0.96, tam.w < 640 ? 0.42 : 0))
    setVista({ k, x: (tam.w - mapa.ancho * k) / 2, y: (tam.h - mapa.alto * k) / 2 })
  }
  useEffect(encajar, [mapa?.id])
  useEffect(() => { if (!movida.current) encajar() }, [tam.w, tam.h])

  const aMapa = (cx, cy) => {
    const r = caja.current.getBoundingClientRect()
    return { x: (cx - r.left - vista.x) / vista.k, y: (cy - r.top - vista.y) / vista.k }
  }
  const zoom = (cx, cy, factor) => setVista((v) => {
    movida.current = true
    const k = Math.min(4, Math.max(0.12, v.k * factor))
    return { k, x: cx - ((cx - v.x) / v.k) * k, y: cy - ((cy - v.y) / v.k) * k }
  })

  const radio = (f) => (mapa.casilla * f.tamano) / 2 - 3
  useImperativeHandle(ref, () => ({
    fichaEn(cx, cy, salvo) {
      const p = aMapa(cx, cy)
      return [...tablero.fichas].reverse().find((f) => f.personaje !== salvo && Math.hypot(f.x - p.x, f.y - p.y) <= Math.max(radio(f), 26 / vista.k)) || null
    },
    centro() {
      const p = { x: (tam.w / 2 - vista.x) / vista.k, y: (tam.h / 2 - vista.y) / vista.k }
      return ajustar(p, 1)
    },
  }))

  const ajustar = (p, tamano) => {
    const c = mapa.casilla
    const eje = (v, max) => {
      const n = mapa.cuadricula ? Math.round((v - (tamano * c) / 2) / c) * c + (tamano * c) / 2 : v
      return Math.min(max, Math.max(0, n))
    }
    return { x: eje(p.x, mapa.ancho), y: eje(p.y, mapa.alto) }
  }

  const dedos = (e) => {
    const [a, b] = e.evt.touches
    if (!b) return null
    const r = caja.current.getBoundingClientRect()
    return { d: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), x: (a.clientX + b.clientX) / 2 - r.left, y: (a.clientY + b.clientY) / 2 - r.top }
  }

  return (
    <div ref={caja} className="absolute inset-0 touch-none overflow-hidden bg-noche">
      {!mapa && <p className="grid h-full place-items-center p-6 text-center text-niebla">El Narrador aún no ha puesto ningún mapa.</p>}
      {mapa && tam.w > 0 && (
        <Stage ref={stage} width={tam.w} height={tam.h} x={vista.x} y={vista.y} scaleX={vista.k} scaleY={vista.k} draggable
          onDragStart={(e) => { if (e.target === stage.current) movida.current = true }}
          onDragMove={(e) => e.target === stage.current && setVista((v) => ({ ...v, x: e.target.x(), y: e.target.y() }))}
          onWheel={(e) => { e.evt.preventDefault(); const p = stage.current.getPointerPosition(); zoom(p.x, p.y, e.evt.deltaY < 0 ? 1.12 : 1 / 1.12) }}
          onTouchStart={(e) => { pellizco.current = dedos(e); if (pellizco.current) stage.current.stopDrag() }}
          onTouchMove={(e) => {
            const d = dedos(e)
            if (d && pellizco.current) { stage.current.stopDrag(); zoom(d.x, d.y, d.d / pellizco.current.d) }
            pellizco.current = d
          }}
          onTouchEnd={() => { pellizco.current = null }}
          onClick={(e) => !e.target.findAncestor('.ficha') && alElegir(null)} onTap={(e) => !e.target.findAncestor('.ficha') && alElegir(null)}>
          <Layer listening={false}>
            <Rect width={mapa.ancho} height={mapa.alto} fill="#1d212c" />
            {img && <Imagen image={img} width={mapa.ancho} height={mapa.alto} />}
            {mapa.cuadricula && <Shape stroke={img ? 'rgba(255,255,255,.22)' : '#30364a'} strokeWidth={1.2} sceneFunc={(ctx, s) => {
              ctx.beginPath()
              for (let x = 0; x <= mapa.ancho; x += mapa.casilla) { ctx.moveTo(x, 0); ctx.lineTo(x, mapa.alto) }
              for (let y = 0; y <= mapa.alto; y += mapa.casilla) { ctx.moveTo(0, y); ctx.lineTo(mapa.ancho, y) }
              ctx.fillStrokeShape(s)
            }} />}
          </Layer>
          <Layer>
            {tablero.fichas.map((f) => {
              const r = radio(f)
              return (
                <Group key={f.id} name="ficha" x={f.x} y={f.y} draggable={f.movible} opacity={f.oculta ? 0.5 : 1}
                  onClick={() => alElegir(f.id)} onTap={() => alElegir(f.id)}
                  onDragStart={() => alElegir(f.id)}
                  onDragMove={(e) => {
                    e.cancelBubble = true
                    const ahora = Date.now()
                    if (ahora - ultimoEnvio.current > 60) { ultimoEnvio.current = ahora; arrastrar(f.id, e.target.x(), e.target.y()) }
                  }}
                  onDragEnd={(e) => {
                    e.cancelBubble = true
                    const nodo = e.target, p = ajustar({ x: nodo.x(), y: nodo.y() }, f.tamano)
                    nodo.position(p)
                    hacer('ficha.mover', { ficha: f.id, ...p }).catch(() => nodo.position({ x: f.x, y: f.y }))
                  }}>
                  <Circle radius={r} fill={f.color} stroke={elegida === f.id ? '#fff' : '#ece6da'} strokeWidth={elegida === f.id ? 6 : 3} shadowColor="#000" shadowBlur={10} shadowOpacity={0.6} dash={f.oculta ? [8, 6] : undefined} />
                  <Text text={iniciales(f.nombre)} fontSize={r * 0.85} fontFamily="Alegreya Sans" fontStyle="bold" fill="#fff" width={r * 2} height={r * 2} offset={{ x: r, y: r }} align="center" verticalAlign="middle" listening={false} />
                  <Text text={f.nombre} fontSize={Math.max(15, 13 / vista.k)} fontFamily="Alegreya Sans" fontStyle="bold" fill="#fff" stroke="#101218" strokeWidth={4} fillAfterStrokeEnabled width={400} offsetX={200} y={r + 5} align="center" listening={false} />
                </Group>
              )
            })}
          </Layer>
        </Stage>
      )}
      {mapa && <div className="absolute right-3 bottom-3 flex flex-col overflow-hidden rounded-md bg-noche-3/95">
        {[['+', 'Acercar', () => zoom(tam.w / 2, tam.h / 2, 1.3)], ['−', 'Alejar', () => zoom(tam.w / 2, tam.h / 2, 1 / 1.3)], ['⤢', 'Ver todo el mapa', encajar]].map(([s, n, f]) => (
          <button key={n} aria-label={n} title={n} onClick={f} className="grid size-10 place-items-center text-xl hover:bg-[#343948]">{s}</button>))}
      </div>}
      <p className="sr-only">{presentes.length} personas conectadas</p>
    </div>
  )
}
