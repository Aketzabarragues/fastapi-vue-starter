<script setup lang="ts">
import { computed, h, onMounted, ref, watch } from 'vue'
import {
  FlexRender,
  useTable,
  createCoreRowModel,
  columnFilteringFeature,
  columnVisibilityFeature,
  rowPaginationFeature,
} from '@tanstack/vue-table'
import type { ColumnDef } from '@tanstack/vue-table'
import type { TableFeatures } from '@tanstack/table-core'
import { Pencil, Plus, RefreshCw, Search, Trash2 } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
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
import type { Page, User, UserRole } from '@/lib/types'

const rows = ref<User[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const pages = ref(0)
const search = ref('')
const roleFilter = ref<string>('all')
const loading = ref(false)

const dialogOpen = ref(false)
const editingId = ref<number | null>(null)
const saving = ref(false)
const formError = ref<string | null>(null)
const form = ref<{ email: string; full_name: string; role: UserRole; password: string }>({
  email: '',
  full_name: '',
  role: 'viewer',
  password: '',
})

async function fetchUsers(): Promise<void> {
  loading.value = true
  try {
    const params = new URLSearchParams({
      page: String(page.value),
      page_size: String(pageSize.value),
    })
    if (search.value.trim()) params.set('search', search.value.trim())
    if (roleFilter.value !== 'all') params.set('role', roleFilter.value)

    const result = await api.get<Page<User>>(`/users?${params.toString()}`)
    rows.value = result.items
    total.value = result.total
    pages.value = result.pages
  } catch (error) {
    toast.error(error instanceof ApiError ? error.message : 'No se pudieron cargar los usuarios')
  } finally {
    loading.value = false
  }
}

let searchTimer: ReturnType<typeof setTimeout> | undefined
watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    void fetchUsers()
  }, 300)
})

watch(roleFilter, () => {
  page.value = 1
  void fetchUsers()
})

const columns: ColumnDef<TableFeatures, User, unknown>[] = [
  {
    accessorKey: 'email',
    header: 'Correo',
    cell: ({ row }) =>
      h('div', { class: 'min-w-0' }, [
        h('p', { class: 'truncate text-sm font-medium' }, row.original.full_name || '—'),
        h('p', { class: 'truncate text-xs text-muted-foreground' }, row.original.email),
      ]),
  },
  {
    accessorKey: 'role',
    header: 'Rol',
    cell: ({ row }) => h(Badge, { variant: 'secondary' }, () => row.original.role),
  },
  {
    accessorKey: 'is_active',
    header: 'Estado',
    cell: ({ row }) =>
      h(
        Badge,
        { variant: row.original.is_active ? 'outline' : 'destructive' },
        () => (row.original.is_active ? 'Activo' : 'Inactivo'),
      ),
  },
  {
    accessorKey: 'created_at',
    header: 'Alta',
    cell: ({ row }) =>
      h(
        'span',
        { class: 'text-xs text-muted-foreground' },
        new Date(row.original.created_at).toLocaleDateString('es-ES'),
      ),
  },
  {
    id: 'actions',
    header: '',
    cell: ({ row }) =>
      h('div', { class: 'flex items-center justify-end gap-1' }, [
        h(
          Button,
          {
            variant: 'ghost',
            size: 'icon-sm',
            title: 'Editar',
            onClick: () => openEdit(row.original),
          },
          () => h(Pencil, { class: 'size-4' }),
        ),
        h(
          Button,
          {
            variant: 'ghost',
            size: 'icon-sm',
            title: 'Eliminar',
            onClick: () => removeUser(row.original),
          },
          () => h(Trash2, { class: 'size-4 text-destructive' }),
        ),
      ]),
  },
]

const table = useTable({
  features: {
    columnFilteringFeature,
    columnVisibilityFeature,
    rowPaginationFeature,
    coreRowModel: createCoreRowModel(),
  },
  data: rows,
  columns,
  manualPagination: true,
  pageCount: computed(() => pages.value),
})

function openCreate(): void {
  editingId.value = null
  form.value = { email: '', full_name: '', role: 'viewer', password: '' }
  formError.value = null
  dialogOpen.value = true
}

function openEdit(user: User): void {
  editingId.value = user.id
  form.value = {
    email: user.email,
    full_name: user.full_name ?? '',
    role: user.role,
    password: '',
  }
  formError.value = null
  dialogOpen.value = true
}

async function save(): Promise<void> {
  saving.value = true
  formError.value = null
  try {
    if (editingId.value === null) {
      if (form.value.password.length < 8) {
        formError.value = 'La contraseña debe tener al menos 8 caracteres'
        return
      }
      await api.post('/users', {
        email: form.value.email,
        full_name: form.value.full_name || null,
        role: form.value.role,
        password: form.value.password,
      })
      toast.success('Usuario creado')
    } else {
      await api.patch(`/users/${editingId.value}`, {
        email: form.value.email,
        full_name: form.value.full_name || null,
        role: form.value.role,
      })
      toast.success('Usuario actualizado')
    }
    dialogOpen.value = false
    await fetchUsers()
  } catch (error) {
    formError.value = error instanceof ApiError ? error.message : 'No se pudo guardar el usuario'
  } finally {
    saving.value = false
  }
}

async function removeUser(user: User): Promise<void> {
  if (!window.confirm(`¿Eliminar a ${user.email}?`)) return
  try {
    await api.delete(`/users/${user.id}`)
    toast.success('Usuario eliminado')
    await fetchUsers()
  } catch (error) {
    toast.error(error instanceof ApiError ? error.message : 'No se pudo eliminar el usuario')
  }
}

function goToPage(next: number): void {
  page.value = next
  void fetchUsers()
}

onMounted(fetchUsers)
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-semibold tracking-tight">Usuarios</h1>
        <p class="text-sm text-muted-foreground">
          {{ total }} registro{{ total === 1 ? '' : 's' }} en el sistema
        </p>
      </div>
      <div class="flex items-center gap-2">
        <Button variant="outline" size="sm" :disabled="loading" @click="fetchUsers">
          <RefreshCw class="size-4" :class="loading ? 'animate-spin' : ''" />
          Actualizar
        </Button>
        <Button size="sm" @click="openCreate">
          <Plus class="size-4" />
          Nuevo usuario
        </Button>
      </div>
    </div>

    <Card>
      <CardContent class="space-y-4">
        <div class="flex flex-wrap items-center gap-3">
          <div class="relative min-w-56 flex-1">
            <Search class="absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              v-model="search"
              placeholder="Buscar por correo o nombre..."
              class="pl-8"
              aria-label="Buscar usuarios"
            />
          </div>
          <Select v-model="roleFilter">
            <SelectTrigger class="w-40" aria-label="Filtrar por rol">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Todos los roles</SelectItem>
              <SelectItem value="admin">Admin</SelectItem>
              <SelectItem value="editor">Editor</SelectItem>
              <SelectItem value="viewer">Viewer</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <Table>
          <TableHeader>
            <TableRow
              v-for="headerGroup in table.getHeaderGroups()"
              :key="headerGroup.id"
            >
              <TableHead
                v-for="header in headerGroup.headers"
                :key="header.id"
                :class="header.column.id === 'actions' ? 'text-right' : ''"
              >
                <FlexRender
                  :render="header.column.columnDef.header"
                  :props="header.getContext()"
                />
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="row in table.getRowModel().rows" :key="row.id">
              <TableCell
                v-for="cell in row.getVisibleCells()"
                :key="cell.id"
                :class="cell.column.id === 'actions' ? 'text-right' : ''"
              >
                <FlexRender :render="cell.column.columnDef.cell" :props="cell.getContext()" />
              </TableCell>
            </TableRow>
            <TableEmpty v-if="rows.length === 0 && !loading">
              <TableCell :colspan="5" class="h-24 text-center text-muted-foreground">
                No hay usuarios que coincidan con la búsqueda
              </TableCell>
            </TableEmpty>
          </TableBody>
        </Table>

        <div class="flex items-center justify-between gap-3">
          <p class="text-xs text-muted-foreground">
            Página {{ page }} de {{ Math.max(pages, 1) }}
          </p>
          <div class="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              :disabled="page <= 1"
              @click="goToPage(page - 1)"
            >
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

    <Dialog v-model:open="dialogOpen">
      <DialogContent class="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{{ editingId === null ? 'Nuevo usuario' : 'Editar usuario' }}</DialogTitle>
          <DialogDescription>
            {{
              editingId === null
                ? 'Crea una cuenta con acceso al panel'
                : 'Modifica los datos de la cuenta'
            }}
          </DialogDescription>
        </DialogHeader>

        <form class="space-y-4" @submit.prevent="save">
          <div
            v-if="formError"
            class="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive"
          >
            {{ formError }}
          </div>

          <div class="space-y-2">
            <Label for="form-email">Correo electrónico</Label>
            <Input id="form-email" v-model="form.email" type="email" required />
          </div>

          <div class="space-y-2">
            <Label for="form-name">Nombre completo</Label>
            <Input id="form-name" v-model="form.full_name" type="text" />
          </div>

          <div class="space-y-2">
            <Label for="form-role">Rol</Label>
            <Select v-model="form.role">
              <SelectTrigger id="form-role" class="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="admin">Admin</SelectItem>
                <SelectItem value="editor">Editor</SelectItem>
                <SelectItem value="viewer">Viewer</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div v-if="editingId === null" class="space-y-2">
            <Label for="form-password">Contraseña</Label>
            <Input
              id="form-password"
              v-model="form.password"
              type="password"
              autocomplete="new-password"
              placeholder="Mínimo 8 caracteres"
            />
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" @click="dialogOpen = false">
              Cancelar
            </Button>
            <Button type="submit" :disabled="saving">
              {{ saving ? 'Guardando...' : 'Guardar' }}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  </div>
</template>
