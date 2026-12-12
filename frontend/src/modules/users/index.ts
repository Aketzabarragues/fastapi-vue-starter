/** Módulo de administración de usuarios. */

import type { ModuloFrontend } from '@/modules/base'

export const modulo: ModuloFrontend = {
  nombre: 'users',
  rutasShell: [
    {
      path: 'users',
      name: 'users',
      component: () => import('@/modules/users/UsersAdminView.vue'),
      meta: { requiresAuth: true, roles: ['admin'], title: 'Usuarios' },
    },
  ],
  menu: [{ titulo: 'Usuarios', ruta: '/users', icono: 'users', roles: ['admin'] }],
}
