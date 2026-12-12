/** Arranque asíncrono de módulos de `main.ts`. */

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const estado = vi.hoisted(() => ({
  eventos: [] as string[],
  modulos: [] as Array<{ nombre: string; iniciar?: () => Promise<void> }>,
}))

vi.mock('vue', () => ({
  createApp: () => ({
    use: () => {
      estado.eventos.push('use')
    },
    mount: () => {
      estado.eventos.push('mount')
    },
  }),
}))

vi.mock('pinia', () => ({ createPinia: () => ({}) }))
vi.mock('./App.vue', () => ({ default: {} }))
vi.mock('@/modules', () => ({ MODULOS: estado.modulos }))
vi.mock('./router', () => ({ router: {} }))

beforeEach(() => {
  vi.resetModules()
  estado.eventos.length = 0
  estado.modulos.length = 0
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('arranque de main.ts', () => {
  it('espera a que todos los módulos terminen iniciar() antes de montar', async () => {
    estado.modulos.push(
      {
        nombre: 'rapido',
        iniciar: async () => {
          estado.eventos.push('iniciar:rapido')
        },
      },
      {
        nombre: 'lento',
        iniciar: async () => {
          await new Promise<void>((resolver) => {
            setTimeout(resolver, 10)
          })
          estado.eventos.push('iniciar:lento')
        },
      },
    )

    await import('./main')

    expect(estado.eventos).toEqual(['use', 'use', 'iniciar:rapido', 'iniciar:lento', 'mount'])
  })

  it('un iniciar() que rechaza se reporta y la app se monta igualmente', async () => {
    const consola = vi.spyOn(console, 'error').mockImplementation(() => {})
    estado.modulos.push(
      {
        nombre: 'roto',
        iniciar: async () => {
          throw new Error('fallo simulado')
        },
      },
      {
        nombre: 'sano',
        iniciar: async () => {
          estado.eventos.push('iniciar:sano')
        },
      },
    )

    await import('./main')

    expect(consola).toHaveBeenCalledOnce()
    expect(consola.mock.calls[0]?.[0]).toContain('roto')
    expect(estado.eventos).toEqual(['use', 'use', 'iniciar:sano', 'mount'])
  })
})