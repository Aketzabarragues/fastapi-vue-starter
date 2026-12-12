/** Guarda de sesión: restaura el estado de autenticación y decide redirecciones. */

import { useAuthStore } from '@/modules/auth/store'
import type { GuardaModulo } from '@/modules/base'

export const guardaAuth: GuardaModulo = async (to) => {
  const auth = useAuthStore()
  await auth.init()

  if (to.meta.public) {
    // Si ya hay sesión, las vistas públicas redirigen al panel.
    if (to.name === 'login' && auth.isAuthenticated) return { name: 'dashboard' }
    return true
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  const roles = to.meta.roles
  if (roles && roles.length > 0 && !auth.hasRole(roles)) {
    return { name: 'dashboard' }
  }

  return true
}
