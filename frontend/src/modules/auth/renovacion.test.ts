/** Renovación de sesión en vuelo (`renovacion.ts`) y su integración con `api`. */

import { beforeEach, describe, expect, it, vi } from 'vitest'

beforeEach(() => {
  vi.resetModules()
  vi.unstubAllGlobals()
})

describe('renovarSesion', () => {
  it('las llamadas concurrentes comparten una única petición', async () => {
    const fetchMock = vi.fn(async () => new Response(null, { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
    const { renovarSesion } = await import('@/modules/auth/renovacion')

    const [primera, segunda] = await Promise.all([renovarSesion(), renovarSesion()])

    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/auth/refresh',
      expect.objectContaining({ method: 'POST' }),
    )
    expect(primera).toBe(true)
    expect(segunda).toBe(true)
  })

  it('tras resolverse, una llamada posterior vuelve a pedir', async () => {
    const fetchMock = vi.fn(async () => new Response(null, { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
    const { renovarSesion } = await import('@/modules/auth/renovacion')

    await renovarSesion()
    await renovarSesion()

    expect(fetchMock).toHaveBeenCalledTimes(2)
  })

  it('un fallo de red devuelve false y libera la promesa para reintentar', async () => {
    const fetchMock = vi.fn()
      .mockRejectedValueOnce(new Error('sin red'))
      .mockResolvedValueOnce(new Response(null, { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
    const { renovarSesion } = await import('@/modules/auth/renovacion')

    expect(await renovarSesion()).toBe(false)
    expect(await renovarSesion()).toBe(true)
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })

  it('dos peticiones concurrentes con 401 comparten una única renovación', async () => {
    const llamadas = { datos: 0, refresh: 0 }
    const fetchMock = vi.fn(async (entrada: string) => {
      if (entrada.endsWith('/auth/refresh')) {
        llamadas.refresh += 1
        return new Response(null, { status: 200 })
      }
      llamadas.datos += 1
      return llamadas.datos <= 2
        ? new Response(null, { status: 401 })
        : new Response(JSON.stringify({ ok: true }), {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          })
    })
    vi.stubGlobal('fetch', fetchMock)

    const { renovarSesion } = await import('@/modules/auth/renovacion')
    const { api, configurarRenovacion } = await import('@/lib/api')
    configurarRenovacion(renovarSesion)

    const [primera, segunda] = await Promise.all([api.get('/uno'), api.get('/dos')])

    expect(llamadas.refresh).toBe(1)
    expect(llamadas.datos).toBe(4)
    expect(primera).toEqual({ ok: true })
    expect(segunda).toEqual({ ok: true })
  })
})