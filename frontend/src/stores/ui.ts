/** Estado de interfaz: tema oscuro/claro y sidebar colapsable, persistidos. */

import { ref, watch } from 'vue'
import { defineStore } from 'pinia'

export type ThemeMode = 'light' | 'dark'

const THEME_KEY = 'fvs.theme'
const SIDEBAR_KEY = 'fvs.sidebar-collapsed'

function readTheme(): ThemeMode {
  const stored = localStorage.getItem(THEME_KEY)
  if (stored === 'light' || stored === 'dark') return stored
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export const useUiStore = defineStore('ui', () => {
  const theme = ref<ThemeMode>(readTheme())
  const sidebarCollapsed = ref(localStorage.getItem(SIDEBAR_KEY) === 'true')

  function applyTheme(): void {
    document.documentElement.classList.toggle('dark', theme.value === 'dark')
    document.documentElement.style.colorScheme = theme.value
  }

  function toggleTheme(): void {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
  }

  function toggleSidebar(): void {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  watch(theme, (value) => {
    localStorage.setItem(THEME_KEY, value)
    applyTheme()
  })

  watch(sidebarCollapsed, (value) => {
    localStorage.setItem(SIDEBAR_KEY, String(value))
  })

  applyTheme()

  return { theme, sidebarCollapsed, toggleTheme, toggleSidebar }
})
