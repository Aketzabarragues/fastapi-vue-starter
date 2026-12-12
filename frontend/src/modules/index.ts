/**
 * Registro de módulos del frontend.
 *
 * Único punto de entrada de los módulos: el router, el layout y las vistas base
 * leen de aquí, nunca importan directamente de `@/modules/<m>`.
 *
 * El orden de MODULOS determina el orden de rutas hijas y de entradas de menú;
 * se mantiene el histórico de la barra lateral (Panel, Usuarios, Auditoría, Perfil).
 */

import type { ModuloFrontend } from '@/modules/base'

import * as audit from '@/modules/audit'
import * as auth from '@/modules/auth'
import * as users from '@/modules/users'

export { useSesion } from '@/modules/auth/sesion'
// Punto de extensión del registro: lo que vive fuera de src/modules/ (layout,
// vistas base) solo puede importar de aquí, incluido el tipo de entrada de menú.
export type { EntradaMenu } from '@/modules/base'

export const MODULOS: ModuloFrontend[] = [
  users.modulo, // modulo:users
  audit.modulo, // modulo:audit
  auth.modulo, // modulo:auth
]

export default MODULOS
