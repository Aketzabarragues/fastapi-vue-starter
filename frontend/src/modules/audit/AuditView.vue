<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RefreshCw, Search } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Table,
  TableBody,
  TableCell,
  TableEmpty,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { api, ApiError } from '@/lib/api'
import type { AuditLog, Page } from '@/lib/types'

const rows = ref<AuditLog[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const pages = ref(0)
const search = ref('')
const actionFilter = ref<string>('all')
const loading = ref(false)

async function fetchAudit(): Promise<void> {
  loading.value = true
  try {
    const params = new URLSearchParams({
      page: String(page.value),
      page_size: String(pageSize.value),
    })
    if (search.value.trim()) params.set('search', search.value.trim())
    if (actionFilter.value !== 'all') params.set('action', actionFilter.value)

    const result = await api.get<Page<AuditLog>>(`/audit?${params.toString()}`)
    rows.value = result.items
    total.value = result.total
    pages.value = result.pages
  } catch (error) {
    toast.error(error instanceof ApiError ? error.message : 'No se pudo cargar la auditoría')
  } finally {
    loading.value = false
  }
}

let searchTimer: ReturnType<typeof setTimeout> | undefined
watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    void fetchAudit()
  }, 300)
})

watch(actionFilter, () => {
  page.value = 1
  void fetchAudit()
})

function goToPage(next: number): void {
  page.value = next
  void fetchAudit()
}

onMounted(fetchAudit)
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-semibold tracking-tight">Auditoría</h1>
        <p class="text-sm text-muted-foreground">
          {{ total }} evento{{ total === 1 ? '' : 's' }} registrado{{ total === 1 ? '' : 's' }}
        </p>
      </div>
      <Button variant="outline" size="sm" :disabled="loading" @click="fetchAudit">
        <RefreshCw class="size-4" :class="loading ? 'animate-spin' : ''" />
        Actualizar
      </Button>
    </div>

    <Card>
      <CardContent class="space-y-4">
        <div class="flex flex-wrap items-center gap-3">
          <div class="relative min-w-56 flex-1">
            <Search class="absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              v-model="search"
              placeholder="Buscar por acción, entidad o detalle..."
              class="pl-8"
              aria-label="Buscar en auditoría"
            />
          </div>
          <Select v-model="actionFilter">
            <SelectTrigger class="w-44" aria-label="Filtrar por acción">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Todas las acciones</SelectItem>
              <SelectItem value="login">login</SelectItem>
              <SelectItem value="logout">logout</SelectItem>
              <SelectItem value="login_failed">login_failed</SelectItem>
              <SelectItem value="forgot_password">forgot_password</SelectItem>
              <SelectItem value="create">create</SelectItem>
              <SelectItem value="update">update</SelectItem>
              <SelectItem value="delete">delete</SelectItem>
              <SelectItem value="change_password">change_password</SelectItem>
              <SelectItem value="reset_password">reset_password</SelectItem>
              <SelectItem value="admin_reset_password">admin_reset_password</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Fecha</TableHead>
              <TableHead>Acción</TableHead>
              <TableHead>Entidad</TableHead>
              <TableHead>Usuario</TableHead>
              <TableHead>Detalle</TableHead>
              <TableHead>IP</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="row in rows" :key="row.id">
              <TableCell class="whitespace-nowrap text-xs text-muted-foreground">
                {{ new Date(row.created_at).toLocaleString('es-ES') }}
              </TableCell>
              <TableCell>
                <Badge variant="secondary">{{ row.action }}</Badge>
              </TableCell>
              <TableCell class="text-sm">{{ row.entity }}</TableCell>
              <TableCell class="text-sm">
                <span v-if="row.user_email">{{ row.user_email }}</span>
                <span v-else class="text-muted-foreground">—</span>
              </TableCell>
              <TableCell class="max-w-56 truncate text-xs text-muted-foreground">
                {{ row.detail ?? '—' }}
              </TableCell>
              <TableCell class="whitespace-nowrap font-mono text-xs text-muted-foreground">
                {{ row.ip_address ?? '—' }}
              </TableCell>
            </TableRow>
            <TableEmpty v-if="rows.length === 0 && !loading">
              <TableCell :colspan="6" class="h-24 text-center text-muted-foreground">
                No hay eventos que coincidan con el filtro
              </TableCell>
            </TableEmpty>
          </TableBody>
        </Table>

        <div class="flex items-center justify-between gap-3">
          <p class="text-xs text-muted-foreground">Página {{ page }} de {{ Math.max(pages, 1) }}</p>
          <div class="flex items-center gap-2">
            <Button variant="outline" size="sm" :disabled="page <= 1" @click="goToPage(page - 1)">
              Anterior
            </Button>
            <Button
              variant="outline"
              size="sm"
              :disabled="page >= pages"
              @click="goToPage(page + 1)"
            >
              Siguiente
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
