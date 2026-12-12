/** Estado de autenticación y permisos del usuario actual. */

import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api, ApiError, request } from '@/lib/api'
import type { User, UserRole } from '@/lib/types'

const ROLE_PERMISSIONS: Record<UserRole, string[]> = {
  admin: ['users:read', 'users:write', 'audit:read', 'profile:write'],
  editor: ['profile:write'],
  viewer: [],
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const loading = ref(false)
  const initialized = ref(false)

  const isAuthenticated = computed(() => user.value !== null)
  const role = computed<UserRole | null>(() => user.value?.role ?? null)
  const isAdmin = computed(() => role.value === 'admin')
  const permissions = computed(() => (role.value ? ROLE_PERMISSIONS[role.value] : []))
  const displayName = computed(() => user.value?.full_name || user.value?.email || '')

  function hasRole(allowed: UserRole[]): boolean {
    return user.value !== null && allowed.includes(user.value.role)
  }

  function can(permission: string): boolean {
    return permissions.value.includes(permission)
  }

  async function login(email: string, password: string): Promise<void> {
    loading.value = true
    try {
      // Un 401 aquí son credenciales incorrectas, no sesión caducada: no renovar.
      await request('/auth/login', {
        method: 'POST',
        body: { email, password },
        skipRefresh: true,
      })
      await fetchMe()
    } finally {
      loading.value = false
    }
  }

  async function fetchMe(): Promise<void> {
    try {
      user.value = await api.get<User>('/auth/me')
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        user.value = null
        return
      }
      throw error
    }
  }

  async function logout(): Promise<void> {
    try {
      await api.post('/auth/logout')
    } finally {
      user.value = null
    }
  }

  /** Restaura la sesión al cargar la aplicación. */
  async function init(): Promise<void> {
    if (initialized.value) return
    loading.value = true
    try {
      await fetchMe()
    } finally {
      initialized.value = true
      loading.value = false
    }
  }

  async function changePassword(currentPassword: string, newPassword: string): Promise<void> {
    await api.post('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    })
  }

  return {
    user,
    loading,
    initialized,
    isAuthenticated,
    role,
    isAdmin,
    permissions,
    displayName,
    hasRole,
    can,
    login,
    fetchMe,
    logout,
    init,
    changePassword,
  }
})
