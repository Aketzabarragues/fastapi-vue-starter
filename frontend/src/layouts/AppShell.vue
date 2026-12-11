<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import {
  ChevronLeft,
  LayoutDashboard,
  Moon,
  ScrollText,
  Sun,
  Users,
  UserRound,
  LogOut,
  Menu,
} from 'lucide-vue-next'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Separator } from '@/components/ui/separator'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const ui = useUiStore()

interface NavItem {
  label: string
  to: string
  icon: typeof LayoutDashboard
  adminOnly?: boolean
}

const navItems: NavItem[] = [
  { label: 'Panel', to: '/', icon: LayoutDashboard },
  { label: 'Usuarios', to: '/users', icon: Users, adminOnly: true },
  { label: 'Auditoría', to: '/audit', icon: ScrollText, adminOnly: true },
  { label: 'Perfil', to: '/profile', icon: UserRound },
]

const visibleItems = computed(() => navItems.filter((item) => !item.adminOnly || auth.isAdmin))

const breadcrumbs = computed(() => {
  const trail: { label: string; to?: string }[] = [{ label: 'Inicio', to: '/' }]
  const title = route.meta.title
  if (title && title !== 'Panel') trail.push({ label: title })
  return trail
})

const initials = computed(() =>
  auth.displayName
    .split(' ')
    .map((part) => part.charAt(0))
    .join('')
    .slice(0, 2)
    .toUpperCase(),
)

async function onLogout(): Promise<void> {
  await auth.logout()
  await router.push({ name: 'login' })
}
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
          :key="item.to"
          :to="item.to"
          class="flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
          :class="
            route.path === item.to
              ? 'bg-sidebar-accent font-medium text-sidebar-accent-foreground'
              : 'text-sidebar-foreground/80'
          "
          :title="ui.sidebarCollapsed ? item.label : undefined"
        >
          <component :is="item.icon" class="size-4 shrink-0" />
          <span v-if="!ui.sidebarCollapsed">{{ item.label }}</span>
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

          <DropdownMenu>
            <DropdownMenuTrigger as-child>
              <Button variant="ghost" size="sm" class="gap-2 pl-2">
                <span
                  class="flex size-6 items-center justify-center rounded-full bg-muted text-[10px] font-semibold"
                >
                  {{ initials }}
                </span>
                <span class="hidden max-w-32 truncate sm:inline">{{ auth.displayName }}</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" class="w-56">
              <DropdownMenuLabel class="flex flex-col gap-1">
                <span class="truncate text-sm font-medium">{{ auth.displayName }}</span>
                <span class="truncate text-xs font-normal text-muted-foreground">
                  {{ auth.user?.email }}
                </span>
                <Badge v-if="auth.role" variant="secondary" class="mt-1 w-fit">
                  {{ auth.role }}
                </Badge>
              </DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem as-child>
                <RouterLink to="/profile">
                  <UserRound class="size-4" />
                  Mi perfil
                </RouterLink>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem variant="destructive" @click="onLogout">
                <LogOut class="size-4" />
                Cerrar sesión
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </header>

      <Separator />

      <main class="flex-1 overflow-y-auto p-6">
        <RouterView />
      </main>
    </div>
  </div>
</template>
