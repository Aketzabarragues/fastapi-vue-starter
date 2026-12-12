/** Módulo de auditoría. */

import type { ModuloFrontend } from '@/modules/base'

export const modulo: ModuloFrontend = {
  nombre: 'audit',
  rutasShell: [
    {
      path: 'audit',
      name: 'audit',
      component: () => import('@/modules/audit/AuditView.vue'),
      meta: { requiresAuth: true, roles: ['admin'], title: 'Auditoría' },
    },
  ],
  menu: [{ titulo: 'Auditoría', ruta: '/audit', icono: 'scroll-text', roles: ['admin'] }],
}
