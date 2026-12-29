// Peticiones HTTP: cuentas, lista de partidas, mapas y auditoría.
const cookie = (n) => document.cookie.split('; ').find((c) => c.startsWith(n + '='))?.split('=')[1]

export async function api(ruta, datos) {
  const op = { headers: {}, credentials: 'same-origin' }
  if (datos !== undefined) {
    op.method = 'POST'
    op.headers['X-CSRFToken'] = cookie('csrftoken') || ''
    if (datos instanceof FormData) op.body = datos
    else {
      op.headers['Content-Type'] = 'application/json'
      op.body = JSON.stringify(datos)
    }
  }
  let r
  try {
    r = await fetch('/api/' + ruta, op)
  } catch {
    throw new Error('No hay conexión con el servidor.')
  }
  const cuerpo = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(cuerpo.error || 'El servidor no pudo atender la petición. Recarga la página.')
  return cuerpo
}
