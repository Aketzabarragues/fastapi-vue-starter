/** Módulo de autenticación: sesiones, perfil y menú de usuario. */

import { configurarRenovacion } from '@/lib/api'
import type { ModuloFrontend } from '@/modules/base'
import { guardaAuth } from '@/modules/auth/guarda'
import MenuUsuario from '@/modules/auth/MenuUsuario.vue'
import { renovarSesion } from '@/modules/auth/renovacion'
import { useSesion } from './sesion'

export const modulo: ModuloFrontend = {
  nombre: 'auth',
  rutasPublicas: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/modules/auth/LoginView.vue'),
      meta: { public: true, title: 'Iniciar sesión' },
    },
    {
      path: '/forgot-password',
      name: 'forgot-password',
      component: () => import('@/modules/auth/ForgotPasswordView.vue'),
      meta: { public: true, title: 'Recuperar contraseña' },
    },
    {
      path: '/reset-password',
      name: 'reset-password',
      component: () => import('@/modules/auth/ResetPasswordView.vue'),
      meta: { public: true, title: 'Restablecer contraseña' },
    },
  ],
  rutasShell: [
    {
      path: 'profile',
      name: 'profile',
      component: () => import('@/modules/auth/ProfileView.vue'),
      meta: { requiresAuth: true, title: 'Perfil' },
    },
  ],
  menu: [{ titulo: 'Perfil', ruta: '/profile', icono: 'user-round' }],
  menuUsuario: MenuUsuario,
  guarda: guardaAuth,
  sesion: useSesion,
  async iniciar(): Promise<void> {
    configurarRenovacion(renovarSesion)
  },
}
