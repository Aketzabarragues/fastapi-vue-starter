/** Contrato común de los módulos del frontend. */

import type { Component } from 'vue'
import type {
  NavigationGuardReturn,
  RouteLocationNormalized,
  RouteLocationNormalizedLoaded,
  RouteRecordRaw,
} from 'vue-router'

/**
 * Guarda de módulo. Equivale a `NavigationGuard` de vue-router pero sin el
 * parámetro `next` (obsoleto y obligatorio en su firma), para poder componerla.
 */
export type GuardaModulo = (
  to: RouteLocationNormalized,
  from: RouteLocationNormalizedLoaded,
) => NavigationGuardReturn | Promise<NavigationGuardReturn>

/** Entrada del menú lateral del módulo. */
export interface EntradaMenu {
  titulo: string
  ruta: string
  icono?: string
  roles?: string[]
}

/** Un módulo agrupa rutas, menú, guarda y arranque de una zona de la aplicación. */
export interface ModuloFrontend {
  nombre: string
  rutasPublicas?: RouteRecordRaw[]
  rutasShell?: RouteRecordRaw[]
  menu?: EntradaMenu[]
  menuUsuario?: Component
  guarda?: GuardaModulo
  iniciar?: () => Promise<void>
}
