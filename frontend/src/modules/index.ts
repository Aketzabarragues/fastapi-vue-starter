/**
 * Registro de módulos del frontend.
 *
 * Único punto de entrada de los módulos: el router, el layout y las vistas base
 * leen de aquí, nunca importan directamente de `@/modules/<m>`.
 *
 * El orden de MODULOS determina el orden de rutas hijas y de entradas de menú;
 * se mantiene el histórico de la barra lateral (Panel, Usuarios, Auditoría, Perfil).
 */

import { computed } from 'vue'

import type { UserRole } from '@/lib/types'
import type { ModuloFrontend, Sesion } from '@/modules/base'

import * as audit from '@/modules/audit'
import * as auth from '@/modules/auth'
import * as users from '@/modules/users'

// Punto de extensión del registro: lo que vive fuera de src/modules/ (layout,
// vistas base) solo puede importar de aquí, incluido el tipo de entrada de menú.
export type { EntradaMenu } from '@/modules/base'

export const MODULOS: ModuloFrontend[] = [
  users.modulo, // modulo:users
  audit.modulo, // modulo:audit
  auth.modulo, // modulo:auth
]

/**
 * Datos de sesión para las vistas base: los aporta el primer módulo de MODULOS
 * que declare `sesion` (hoy, auth) y se devuelven sus propias refs. Sin ningún
 * módulo que la declare, sesión anónima.
 */
export function useSesion(): Sesion {
  for (const modulo of MODULOS) {
    if (modulo.sesion) {
      return modulo.sesion()
    }
  }
  return {
    isAdmin: computed(() => false),
    role: computed<UserRole>(() => 'viewer'),
  }
}

export default MODULOS