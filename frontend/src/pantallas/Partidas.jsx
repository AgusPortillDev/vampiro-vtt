import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function Partidas({ usuario, ir, codigo, alSalir }) {
  const [lista, setLista] = useState(null)
  const [nombre, setNombre] = useState('')
  const [cod, setCod] = useState(codigo)
  const [error, setError] = useState('')

  useEffect(() => { api('partidas').then((r) => setLista(r.partidas)).catch((e) => setError(e.message)) }, [])

  const entrar = (promesa) => promesa.then((r) => ir('/partida/' + r.id)).catch((e) => setError(e.message))

  return (
    <main className="mx-auto max-w-3xl p-5 sm:pt-12">
      <header className="mb-8 flex items-end justify-between gap-4">
        <h1 className="font-titulo text-5xl font-semibold leading-none">Tus partidas</h1>
        <button className="min-h-10 text-niebla underline underline-offset-4 hover:text-hueso" onClick={alSalir}>Salir de {usuario.nombre}</button>
      </header>
      {error && <p role="alert" className="mb-4 rounded-md bg-sangre px-4 py-2.5 font-bold text-white">{error}</p>}

      <ul className="mb-8 divide-y divide-noche-3 border-y border-noche-3">
        {lista?.map((p) => (
          <li key={p.id}>
            <button onClick={() => ir('/partida/' + p.id)} className="flex w-full items-center justify-between gap-4 py-4 text-left hover:bg-noche-2">
              <span><span className="block text-xl font-bold">{p.nombre}</span>
                <span className="text-niebla">{p.rol === 'gm' ? 'Eres el Narrador' : 'Eres jugador'}, {p.miembros} {p.miembros === 1 ? 'persona' : 'personas'}</span></span>
              <span className={p.abierta ? 'font-bold text-sangre-2' : 'text-niebla'}>{p.abierta ? 'Sesión abierta' : 'Cerrada'}</span>
            </button>
          </li>
        ))}
        {lista?.length === 0 && <li className="py-6 text-niebla">Aún no tienes partidas. Crea una como Narrador o únete con el código que te pasen.</li>}
        {!lista && !error && <li className="py-6 text-niebla">Cargando…</li>}
      </ul>

      <div className="grid gap-5 sm:grid-cols-2">
        <form className="papel rounded-lg p-5" onSubmit={(e) => { e.preventDefault(); entrar(api('partidas/unirse', { codigo: cod })) }}>
          <h2 className="mb-3 text-xl font-extrabold">Unirme a una partida</h2>
          <label className="etiqueta" htmlFor="codigo">Código de invitación</label>
          <input id="codigo" className="campo mb-3 uppercase tracking-widest" required maxLength={8} value={cod} onChange={(e) => setCod(e.target.value)} />
          <button className="boton-sangre w-full">Unirme</button>
        </form>
        <form className="papel rounded-lg p-5" onSubmit={(e) => { e.preventDefault(); entrar(api('partidas', { nombre })) }}>
          <h2 className="mb-3 text-xl font-extrabold">Crear una partida</h2>
          <label className="etiqueta" htmlFor="nombre">Nombre de la crónica</label>
          <input id="nombre" className="campo mb-3" required maxLength={80} value={nombre} onChange={(e) => setNombre(e.target.value)} />
          <button className="boton-papel w-full">Crear como Narrador</button>
        </form>
      </div>
    </main>
  )
}
