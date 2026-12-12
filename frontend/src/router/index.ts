/** Rutas de la aplicación construidas desde el registro de módulos. */

import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

import { MODULOS } from '@/modules'
import type { UserRole } from '@/lib/types'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    roles?: UserRole[]
    title?: string
    public?: boolean
  }
}

const routes: RouteRecordRaw[] = [
  ...MODULOS.flatMap((modulo) => modulo.rutasPublicas ?? []),
  {
    path: '/',
    component: () => import('@/layouts/AppShell.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'dashboard',
        component: () => import('@/views/DashboardView.vue'),
        meta: { requiresAuth: true, title: 'Panel' },
      },
      ...MODULOS.flatMap((modulo) => modulo.rutasShell ?? []),
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { public: true, title: 'Página no encontrada' },
  },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

// Un solo beforeEach que compone las guardas de los módulos (hoy, solo auth):
// la primera que devuelva una redirección la propaga; `true` o nada permite seguir.
router.beforeEach(async (to, from) => {
  for (const modulo of MODULOS) {
    if (!modulo.guarda) continue
    const resultado = await modulo.guarda(to, from)
    if (resultado !== undefined && resultado !== true) return resultado
  }
  return true
})

router.afterEach((to) => {
  const title = to.meta.title
  document.title = title ? `${title} · FastAPI Vue Starter` : 'FastAPI Vue Starter'
})
