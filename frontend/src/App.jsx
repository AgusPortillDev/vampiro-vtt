import { useEffect, useState } from 'react'
import { api } from './api.js'
import Acceso from './pantallas/Acceso.jsx'
import Partidas from './pantallas/Partidas.jsx'
import Mesa from './pantallas/Mesa.jsx'

const leerRuta = () => {
  const [, seccion, valor] = location.pathname.split('/')
  return { seccion, valor }
}

export default function App() {
  const [usuario, setUsuario] = useState(undefined)
  const [ruta, setRuta] = useState(leerRuta)
  const [error, setError] = useState('')

  useEffect(() => {
    api('yo').then((r) => setUsuario(r.usuario)).catch((e) => setError(e.message))
    const f = () => setRuta(leerRuta())
    addEventListener('popstate', f)
    return () => removeEventListener('popstate', f)
  }, [])

  const ir = (camino) => {
    history.pushState(null, '', camino)
    setRuta(leerRuta())
  }

  if (error) return <p className="p-8 text-center">{error}</p>
  if (usuario === undefined) return <p className="p-8 text-center text-niebla">Cargando…</p>
  if (!usuario) return <Acceso alEntrar={setUsuario} invitado={ruta.seccion === 'unirse'} />
  if (ruta.seccion === 'partida' && ruta.valor) return <Mesa key={ruta.valor} id={ruta.valor} usuario={usuario} ir={ir} />
  return <Partidas usuario={usuario} ir={ir} codigo={ruta.seccion === 'unirse' ? ruta.valor : ''}
    alSalir={() => api('salir', {}).then(() => location.assign('/'))} />
}
