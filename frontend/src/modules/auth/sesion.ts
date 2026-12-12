/** Datos de sesión que las vistas base necesitan sin importar el store de auth. */

import { computed } from 'vue'

import { useAuthStore } from '@/stores/auth'

export function useSesion() {
  const auth = useAuthStore()
  return {
    isAdmin: computed(() => auth.isAdmin),
    role: computed(() => auth.role),
  }
}
