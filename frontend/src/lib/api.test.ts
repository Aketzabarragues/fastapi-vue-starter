/** Cliente HTTP (`api.ts`): renovación y reintento ante un 401. */

import { beforeEach, describe, expect, it, vi } from 'vitest'

function respuestaJson(cuerpo: unknown): Response {
  return new Response(JSON.stringify(cuerpo), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

beforeEach(() => {
  vi.resetModules()
  vi.unstubAllGlobals()
})

describe('api.request ante 401', () => {
  it('renueva y reintenta una sola vez', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(null, { status: 401 }))
      .mockResolvedValueOnce(respuestaJson({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)

    const { api, configurarRenovacion } = await import('@/lib/api')
    configurarRenovacion(async () => true)

    await expect(api.get('/algo')).resolves.toEqual({ ok: true })
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })

  it('si el reintento también da 401, no vuelve a renovar', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(null, { status: 401 }))
      .mockResolvedValueOnce(new Response(null, { status: 401 }))
    vi.stubGlobal('fetch', fetchMock)

    const { api, ApiError, configurarRenovacion } = await import('@/lib/api')
    const renovar = vi.fn(async () => true)
    configurarRenovacion(renovar)

    await expect(api.get('/algo')).rejects.toBeInstanceOf(ApiError)
    expect(renovar).toHaveBeenCalledTimes(1)
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })

  it('si la renovación falla, propaga el 401 como ApiError', async () => {
    const fetchMock = vi.fn(async () => new Response(null, { status: 401 }))
    vi.stubGlobal('fetch', fetchMock)

    const { api, ApiError, configurarRenovacion } = await import('@/lib/api')
    configurarRenovacion(async () => false)

    const error = await api.get('/algo').catch((motivo: unknown) => motivo)
    expect(error).toBeInstanceOf(ApiError)
    expect((error as InstanceType<typeof ApiError>).status).toBe(401)
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})