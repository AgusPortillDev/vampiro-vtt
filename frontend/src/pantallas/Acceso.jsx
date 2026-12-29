import { useState } from 'react'
import { api } from '../api.js'

export default function Acceso({ alEntrar, invitado }) {
  const [nuevo, setNuevo] = useState(invitado)
  const [d, setD] = useState({ nombre: '', clave: '' })
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  const enviar = async (e) => {
    e.preventDefault()
    setEnviando(true)
    setError('')
    try {
      const r = await api(nuevo ? 'registro' : 'entrar', d)
      await api('yo') // renueva la cookie CSRF tras iniciar sesión
      alEntrar(r.usuario)
    } catch (err) {
      setError(err.message)
      setEnviando(false)
    }
  }

  return (
    <main className="grid min-h-full place-items-center p-5">
      <form onSubmit={enviar} className="w-full max-w-sm">
        <h1 className="font-titulo text-7xl font-semibold leading-none text-hueso">Vitae</h1>
        <p className="mt-2 mb-7 text-lg text-niebla">
          {invitado ? 'Te han invitado a una partida de Vampiro. Crea tu cuenta para sentarte a la mesa.' : 'Mesa virtual para Vampiro: La Mascarada, quinta edición.'}
        </p>
        <div className="papel space-y-4 rounded-lg p-5">
          <label className="block"><span className="etiqueta">Nombre</span>
            <input className="campo" required minLength={3} maxLength={30} autoComplete="username" value={d.nombre}
              onChange={(e) => setD({ ...d, nombre: e.target.value })} /></label>
          <label className="block"><span className="etiqueta">Contraseña{nuevo && ' (8 caracteres o más)'}</span>
            <input className="campo" type="password" required minLength={nuevo ? 8 : 1} autoComplete={nuevo ? 'new-password' : 'current-password'}
              value={d.clave} onChange={(e) => setD({ ...d, clave: e.target.value })} /></label>
          {error && <p role="alert" className="font-bold text-sangre">{error}</p>}
          <button className="boton-sangre w-full" disabled={enviando}>{nuevo ? 'Crear cuenta' : 'Entrar'}</button>
        </div>
        <button type="button" className="mt-4 min-h-10 text-niebla underline underline-offset-4 hover:text-hueso" onClick={() => { setNuevo(!nuevo); setError('') }}>
          {nuevo ? 'Ya tengo cuenta' : 'Crear una cuenta nueva'}
        </button>
      </form>
    </main>
  )
}
