/** Módulo de autenticación: sesiones, perfil y menú de usuario. */

import { configurarRenovacion } from '@/lib/api'
import type { ModuloFrontend } from '@/modules/base'
import { guardaAuth } from '@/modules/auth/guarda'
import MenuUsuario from '@/modules/auth/MenuUsuario.vue'
import { renovarSesion } from '@/modules/auth/renovacion'

export const modulo: ModuloFrontend = {
  nombre: 'auth',
  rutasPublicas: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { public: true, title: 'Iniciar sesión' },
    },
    {
      path: '/forgot-password',
      name: 'forgot-password',
      component: () => import('@/views/ForgotPasswordView.vue'),
      meta: { public: true, title: 'Recuperar contraseña' },
    },
    {
      path: '/reset-password',
      name: 'reset-password',
      component: () => import('@/views/ResetPasswordView.vue'),
      meta: { public: true, title: 'Restablecer contraseña' },
    },
  ],
  rutasShell: [
    {
      path: 'profile',
      name: 'profile',
      component: () => import('@/views/ProfileView.vue'),
      meta: { requiresAuth: true, title: 'Perfil' },
    },
  ],
  menu: [{ titulo: 'Perfil', ruta: '/profile', icono: 'user-round' }],
  menuUsuario: MenuUsuario,
  guarda: guardaAuth,
  async iniciar(): Promise<void> {
    configurarRenovacion(renovarSesion)
  },
}
