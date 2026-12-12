<script setup lang="ts">
import { onMounted, ref } from 'vue'
import {
  Activity,
  Database,
  RefreshCw,
  Server,
  ShieldCheck,
  Users,
} from 'lucide-vue-next'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { api } from '@/lib/api'
import type { HealthStatus, Page, User } from '@/lib/types'
import { useSesion } from '@/modules'
import { useUiStore } from '@/stores/ui'

const { isAdmin, role } = useSesion()
const ui = useUiStore()

const health = ref<HealthStatus | null>(null)
const healthError = ref<string | null>(null)
const loading = ref(false)

interface Kpi {
  label: string
  value: string
  hint: string
  icon: typeof Users
}

const kpis = ref<Kpi[]>([])
const recentUsers = ref<User[]>([])

async function loadDashboard(): Promise<void> {
  loading.value = true
  healthError.value = null
  try {
    const status = await api.get<HealthStatus>('/health')
    health.value = status

    if (isAdmin.value) {
      const page = await api.get<Page<User>>('/users?page=1&page_size=5')
      recentUsers.value = page.items
      kpis.value = [
        {
          label: 'Usuarios',
          value: String(page.total),
          hint: 'Registros en el sistema',
          icon: Users,
        },
      ]
    } else {
      kpis.value = [
        {
          label: 'Sesión',
          value: role.value ?? '—',
          hint: 'Rol asignado',
          icon: ShieldCheck,
        },
      ]
    }
  } catch (error) {
    healthError.value = error instanceof Error ? error.message : 'Error al consultar el estado'
  } finally {
    loading.value = false
  }
}

onMounted(loadDashboard)
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-semibold tracking-tight">Panel</h1>
        <p class="text-sm text-muted-foreground">
          Estado del sistema y actividad reciente
        </p>
      </div>
      <Button variant="outline" size="sm" :disabled="loading" @click="loadDashboard">
        <RefreshCw class="size-4" :class="loading ? 'animate-spin' : ''" />
        Actualizar
      </Button>
    </div>

    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Card v-for="kpi in kpis" :key="kpi.label">
        <CardHeader class="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardDescription>{{ kpi.label }}</CardDescription>
          <component :is="kpi.icon" class="size-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div class="text-2xl font-semibold tracking-tight">{{ kpi.value }}</div>
          <p class="text-xs text-muted-foreground">{{ kpi.hint }}</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader class="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardDescription>Base de datos</CardDescription>
          <Database class="size-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div class="flex items-center gap-2">
            <span class="text-2xl font-semibold tracking-tight">
              {{ health ? 'Operativa' : '—' }}
            </span>
            <Badge :variant="health ? 'default' : 'destructive'">
              {{ health ? 'ok' : 'error' }}
            </Badge>
          </div>
          <p class="text-xs text-muted-foreground">Conexión verificada por el backend</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader class="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardDescription>Entorno</CardDescription>
          <Server class="size-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div class="text-2xl font-semibold tracking-tight capitalize">
            {{ ui.theme === 'dark' ? 'Oscuro' : 'Claro' }}
          </div>
          <p class="text-xs text-muted-foreground">Tema activo de la interfaz</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader class="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardDescription>API</CardDescription>
          <Activity class="size-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div class="text-2xl font-semibold tracking-tight">
            {{ healthError ? 'Caída' : 'Operativa' }}
          </div>
          <p class="text-xs text-muted-foreground">
            {{ healthError ?? 'Endpoint /health responde correctamente' }}
          </p>
        </CardContent>
      </Card>
    </div>

    <Card v-if="isAdmin && recentUsers.length > 0">
      <CardHeader>
        <CardTitle class="text-base">Usuarios recientes</CardTitle>
        <CardDescription>Últimos registros dados de alta en el sistema</CardDescription>
      </CardHeader>
      <CardContent class="space-y-2">
        <div
          v-for="item in recentUsers"
          :key="item.id"
          class="flex items-center justify-between gap-4 py-1"
        >
          <div class="min-w-0">
            <p class="truncate text-sm font-medium">{{ item.full_name || item.email }}</p>
            <p class="truncate text-xs text-muted-foreground">{{ item.email }}</p>
          </div>
          <div class="flex shrink-0 items-center gap-2">
            <Badge variant="secondary">{{ item.role }}</Badge>
            <Badge :variant="item.is_active ? 'outline' : 'destructive'">
              {{ item.is_active ? 'activo' : 'inactivo' }}
            </Badge>
          </div>
        </div>
        <Separator />
        <Button variant="ghost" size="sm" as-child>
          <RouterLink to="/users">Ver todos los usuarios</RouterLink>
        </Button>
      </CardContent>
    </Card>
  </div>
</template>
