// Conexión en vivo con una partida. El servidor manda el estado inicial y después
// solo los cambios que este usuario puede ver.
import { useCallback, useEffect, useRef, useState } from 'react'

const poner = (lista, id, datos) => {
  if (!datos) return lista.filter((x) => x.id !== id)
  return lista.some((x) => x.id === id) ? lista.map((x) => (x.id === id ? datos : x)) : [...lista, datos]
}

function aplicar(e, { clase, id, datos }) {
  switch (clase) {
    case 'partida': case 'catalogo': case 'tablero': return { ...e, [clase]: datos }
    case 'personaje': return { ...e, personajes: poner(e.personajes, id, datos) }
    case 'ficha': return { ...e, tablero: { ...e.tablero, fichas: poner(e.tablero.fichas, id, datos) } }
    case 'evento': return { ...e, eventos: poner(e.eventos, id, datos).slice(-200), ultimo: datos }
    case 'auditoria': return { ...e, auditoria: [datos, ...e.auditoria].slice(0, 300) }
    default: return e
  }
}

export function useSala(partidaId) {
  const [estado, setEstado] = useState(null)
  const [conexion, setConexion] = useState('conectando') // conectando | abierta | perdida | expulsado
  const ws = useRef(null)
  const pendientes = useRef(new Map())
  const ref = useRef(0)

  useEffect(() => {
    let vivo = true, intentos = 0, espera, latido
    const abrir = () => {
      const s = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/partidas/${partidaId}`)
      ws.current = s
      s.onmessage = (ev) => {
        const m = JSON.parse(ev.data)
        if (m.tipo === 'estado') {
          intentos = 0
          setConexion('abierta')
          setEstado((prev) => ({ ...m, presentes: prev?.presentes || [], auditoria: [], ultimo: null }))
        } else if (m.tipo === 'cambios') setEstado((e) => e && m.cambios.reduce(aplicar, e))
        else if (m.tipo === 'presentes') setEstado((e) => e && { ...e, presentes: m.ids })
        else if (m.tipo === 'arrastre') setEstado((e) => e && { ...e, tablero: { ...e.tablero, fichas: e.tablero.fichas.map((f) => (f.id === m.id ? { ...f, x: m.x, y: m.y } : f)) } })
        else if (m.tipo === 'expulsado') { vivo = false; setConexion('expulsado') }
        else if (m.tipo === 'ok' || m.tipo === 'error') {
          const p = pendientes.current.get(m.ref)
          pendientes.current.delete(m.ref)
          if (m.tipo === 'ok') p?.resolve(m.datos)
          else p?.reject(new Error(m.texto))
        }
      }
      s.onclose = (ev) => {
        pendientes.current.forEach((p) => p.reject(new Error('Se perdió la conexión. Comprueba si el cambio se guardó.')))
        pendientes.current.clear()
        if (!vivo) return
        if (ev.code === 4403) return setConexion('expulsado')
        setConexion('perdida')
        espera = setTimeout(abrir, Math.min(15000, 800 * 2 ** intentos++))
      }
    }
    abrir()
    latido = setInterval(() => ws.current?.readyState === 1 && ws.current.send('{"accion":"latido"}'), 25000)
    return () => { vivo = false; clearTimeout(espera); clearInterval(latido); ws.current?.close() }
  }, [partidaId])

  const hacer = useCallback((accion, datos = {}) => new Promise((resolve, reject) => {
    if (ws.current?.readyState !== 1) return reject(new Error('Sin conexión. Reconectando…'))
    const n = ++ref.current
    pendientes.current.set(n, { resolve, reject })
    ws.current.send(JSON.stringify({ accion, datos, ref: n }))
  }), [])

  const arrastrar = useCallback((ficha, x, y) => {
    if (ws.current?.readyState === 1) ws.current.send(JSON.stringify({ accion: 'ficha.arrastrar', datos: { ficha, x, y } }))
  }, [])

  return { estado, conexion, hacer, arrastrar }
}
