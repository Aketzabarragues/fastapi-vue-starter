<script setup lang="ts">
import { computed } from 'vue'
import type { Component } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import {
  ChevronLeft,
  LayoutDashboard,
  Menu,
  Moon,
  ScrollText,
  Sun,
  UserRound,
  Users,
} from 'lucide-vue-next'

import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import type { EntradaMenu } from '@/modules/base'
import { MODULOS, useSesion } from '@/modules'
import { useUiStore } from '@/stores/ui'

const route = useRoute()
const ui = useUiStore()
const { role } = useSesion()

const ICONOS: Record<string, Component> = {
  'layout-dashboard': LayoutDashboard,
  'scroll-text': ScrollText,
  users: Users,
  'user-round': UserRound,
}

const menu: EntradaMenu[] = [
  { titulo: 'Panel', ruta: '/', icono: 'layout-dashboard' },
  ...MODULOS.flatMap((modulo) => modulo.menu ?? []),
]

const visibleItems = computed(() =>
  menu.filter((item) => !item.roles || item.roles.includes(role.value ?? '')),
)

// El menú de usuario lo aporta el primer módulo que lo registre (hoy, auth).
const menuUsuario = MODULOS.find((modulo) => modulo.menuUsuario)?.menuUsuario

const breadcrumbs = computed(() => {
  const trail: { label: string; to?: string }[] = [{ label: 'Inicio', to: '/' }]
  const title = route.meta.title
  if (title && title !== 'Panel') trail.push({ label: title })
  return trail
})
</script>

<template>
  <div class="flex min-h-screen bg-background">
    <!-- Sidebar -->
    <aside
      class="flex shrink-0 flex-col border-r bg-sidebar text-sidebar-foreground transition-[width] duration-200"
      :class="ui.sidebarCollapsed ? 'w-14' : 'w-60'"
    >
      <div class="flex h-14 items-center gap-2 border-b px-3">
        <div
          class="flex size-8 shrink-0 items-center justify-center rounded-md bg-primary text-xs font-bold text-primary-foreground"
        >
          FV
        </div>
        <span v-if="!ui.sidebarCollapsed" class="truncate text-sm font-semibold">
          FastAPI Vue Starter
        </span>
      </div>

      <nav class="flex-1 space-y-1 overflow-y-auto p-2">
        <RouterLink
          v-for="item in visibleItems"
          :key="item.ruta"
          :to="item.ruta"
          class="flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
          :class="
            route.path === item.ruta
              ? 'bg-sidebar-accent font-medium text-sidebar-accent-foreground'
              : 'text-sidebar-foreground/80'
          "
          :title="ui.sidebarCollapsed ? item.titulo : undefined"
        >
          <component :is="ICONOS[item.icono ?? '']" class="size-4 shrink-0" />
          <span v-if="!ui.sidebarCollapsed">{{ item.titulo }}</span>
        </RouterLink>
      </nav>

      <div class="border-t p-2">
        <Button
          variant="ghost"
          size="sm"
          class="w-full justify-start gap-3 text-sidebar-foreground/80"
          @click="ui.toggleSidebar()"
        >
          <ChevronLeft class="size-4 shrink-0 transition-transform" :class="ui.sidebarCollapsed ? 'rotate-180' : ''" />
          <span v-if="!ui.sidebarCollapsed">Colapsar</span>
        </Button>
      </div>
    </aside>

    <!-- Contenido -->
    <div class="flex min-w-0 flex-1 flex-col">
      <header class="flex h-14 shrink-0 items-center gap-3 border-b bg-background px-4">
        <Button variant="ghost" size="icon-sm" class="md:hidden" @click="ui.toggleSidebar()">
          <Menu class="size-4" />
        </Button>

        <nav class="flex items-center gap-1 text-sm text-muted-foreground">
          <template v-for="(crumb, index) in breadcrumbs" :key="index">
            <span v-if="index > 0" class="text-muted-foreground/50">/</span>
            <RouterLink v-if="crumb.to" :to="crumb.to" class="hover:text-foreground">
              {{ crumb.label }}
            </RouterLink>
            <span v-else class="font-medium text-foreground">{{ crumb.label }}</span>
          </template>
        </nav>

        <div class="ml-auto flex items-center gap-2">
          <Button
            variant="ghost"
            size="icon-sm"
            :aria-label="ui.theme === 'dark' ? 'Usar tema claro' : 'Usar tema oscuro'"
            @click="ui.toggleTheme()"
          >
            <Sun v-if="ui.theme === 'dark'" class="size-4" />
            <Moon v-else class="size-4" />
          </Button>

          <component :is="menuUsuario" />
        </div>
      </header>

      <Separator />

      <main class="flex-1 overflow-y-auto p-6">
        <RouterView />
      </main>
    </div>
  </div>
</template>
