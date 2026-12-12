/** Renovación del access token ante un 401. */

let refreshPromise: Promise<boolean> | null = null

/**
 * Renueva la sesión con fetch directo (no pasa por `api`) para no reentrar
 * en la lógica de 401 del cliente HTTP. Devuelve true si la renovación fue ok.
 */
export async function renovarSesion(): Promise<boolean> {
  refreshPromise ??= (async () => {
    try {
      const response = await fetch('/api/v1/auth/refresh', {
        method: 'POST',
        credentials: 'include',
      })
      return response.ok
    } catch {
      return false
    } finally {
      // Libera el refresh en curso para que la siguiente llamada pueda reintentar.
      queueMicrotask(() => {
        refreshPromise = null
      })
    }
  })()
  return refreshPromise
}
