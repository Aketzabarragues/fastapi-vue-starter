/** Store de auth (`store.ts`): restauración de sesión y login ante 401. */

import { beforeEach, describe, expect, it, vi } from 'vitest'

const USUARIO = {
  id: 1,
  email: 'ana@example.com',
  full_name: 'Ana',
  role: 'admin',
  is_active: true,
  created_at: '2026-01-01T00:00:00Z',
}

interface Contadores {
  me: number
  refresh: number
  login: number
}

function json(cuerpo: unknown, status = 200): Response {
  return new Response(JSON.stringify(cuerpo), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

beforeEach(() => {
  vi.resetModules()
  vi.unstubAllGlobals()
})

/** Importa todo dinámicamente tras el reset para compartir instancia de módulos. */
async function prepararStore() {
  const { createPinia, setActivePinia } = await import('pinia')
  setActivePinia(createPinia())
  const { useAuthStore } = await import('@/modules/auth/store')
  const { renovarSesion } = await import('@/modules/auth/renovacion')
  const { configurarRenovacion } = await import('@/lib/api')
  configurarRenovacion(renovarSesion)
  return useAuthStore()
}

describe('init() restaura la sesión', () => {
  it('con access caducado y refresh válido termina autenticado', async () => {
    const llamadas: Contadores = { me: 0, refresh: 0, login: 0 }
    const fetchMock = vi.fn(async (entrada: string) => {
      if (entrada.endsWith('/auth/refresh')) {
        llamadas.refresh += 1
        return new Response(null, { status: 200 })
      }
      llamadas.me += 1
      return llamadas.me === 1 ? new Response(null, { status: 401 }) : json(USUARIO)
    })
    vi.stubGlobal('fetch', fetchMock)
    const store = await prepararStore()

    await store.init()

    expect(llamadas.refresh).toBe(1)
    expect(llamadas.me).toBe(2)
    expect(store.user).not.toBeNull()
    expect(store.isAuthenticated).toBe(true)
    expect(store.initialized).toBe(true)
  })

  it('sin sesión alguna no entra en bucle de renovaciones', async () => {
    const llamadas: Contadores = { me: 0, refresh: 0, login: 0 }
    const fetchMock = vi.fn(async (entrada: string) => {
      if (entrada.endsWith('/auth/refresh')) {
        llamadas.refresh += 1
        return new Response(null, { status: 401 })
      }
      llamadas.me += 1
      return new Response(null, { status: 401 })
    })
    vi.stubGlobal('fetch', fetchMock)
    const store = await prepararStore()

    await store.init()

    expect(store.user).toBeNull()
    expect(llamadas.refresh).toBeLessThanOrEqual(1)
    expect(llamadas.me).toBeLessThanOrEqual(2)
    expect(store.initialized).toBe(true)
  })

  it('un refresh inválido o expirado no propaga excepción', async () => {
    const fetchMock = vi.fn(async (entrada: string) => {
      if (entrada.endsWith('/auth/refresh')) {
        return new Response(null, { status: 401 })
      }
      return new Response(null, { status: 401 })
    })
    vi.stubGlobal('fetch', fetchMock)
    const store = await prepararStore()

    await expect(store.init()).resolves.toBeUndefined()
    expect(store.user).toBeNull()
  })

  it('llamadas concurrentes a init() provocan una sola renovación', async () => {
    const llamadas: Contadores = { me: 0, refresh: 0, login: 0 }
    const fetchMock = vi.fn(async (entrada: string) => {
      if (entrada.endsWith('/auth/refresh')) {
        llamadas.refresh += 1
        return new Response(null, { status: 200 })
      }
      llamadas.me += 1
      return llamadas.me <= 2 ? new Response(null, { status: 401 }) : json(USUARIO)
    })
    vi.stubGlobal('fetch', fetchMock)
    const store = await prepararStore()

    await Promise.all([store.init(), store.init()])

    expect(llamadas.refresh).toBe(1)
  })
})

describe('login', () => {
  it('con credenciales incorrectas propaga 401 sin intentar renovar', async () => {
    const llamadas: Contadores = { me: 0, refresh: 0, login: 0 }
    const fetchMock = vi.fn(async (entrada: string) => {
      if (entrada.endsWith('/auth/login')) {
        llamadas.login += 1
        return json({ detail: 'Credenciales incorrectas' }, 401)
      }
      if (entrada.endsWith('/auth/refresh')) {
        llamadas.refresh += 1
        return new Response(null, { status: 200 })
      }
      llamadas.me += 1
      return json(USUARIO)
    })
    vi.stubGlobal('fetch', fetchMock)
    const store = await prepararStore()
    const { ApiError } = await import('@/lib/api')

    const error = await store.login('ana@example.com', 'mal').catch((motivo: unknown) => motivo)

    expect(error).toBeInstanceOf(ApiError)
    expect((error as InstanceType<typeof ApiError>).status).toBe(401)
    expect(llamadas.login).toBe(1)
    expect(llamadas.refresh).toBe(0)
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})