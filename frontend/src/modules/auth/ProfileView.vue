<script setup lang="ts">
import { ref } from 'vue'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { KeyRound, ShieldCheck } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { ApiError } from '@/lib/api'
import { useAuthStore } from '@/modules/auth/store'

const auth = useAuthStore()
const saving = ref(false)
const formError = ref<string | null>(null)

const schema = toTypedSchema(
  z
    .object({
      current_password: z.string().min(1, 'La contraseña actual es obligatoria'),
      new_password: z.string().min(8, 'Mínimo 8 caracteres'),
      confirm_password: z.string().min(1, 'Confirma la contraseña'),
    })
    .refine((data) => data.new_password === data.confirm_password, {
      message: 'Las contraseñas no coinciden',
      path: ['confirm_password'],
    }),
)

const { handleSubmit, defineField, errors, resetForm } = useForm({
  validationSchema: schema,
  initialValues: { current_password: '', new_password: '', confirm_password: '' },
})

const [currentPassword, currentPasswordAttrs] = defineField('current_password')
const [newPassword, newPasswordAttrs] = defineField('new_password')
const [confirmPassword, confirmPasswordAttrs] = defineField('confirm_password')

const onSubmit = handleSubmit(async (values) => {
  saving.value = true
  formError.value = null
  try {
    await auth.changePassword(values.current_password, values.new_password)
    toast.success('Contraseña actualizada')
    resetForm()
  } catch (error) {
    formError.value = error instanceof ApiError ? error.message : 'No se pudo actualizar la contraseña'
  } finally {
    saving.value = false
  }
})
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="text-2xl font-semibold tracking-tight">Mi perfil</h1>
      <p class="text-sm text-muted-foreground">Datos de la cuenta y cambio de contraseña</p>
    </div>

    <div class="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle class="text-base">Datos de la cuenta</CardTitle>
          <CardDescription>Información asociada a tu usuario</CardDescription>
        </CardHeader>
        <CardContent class="space-y-4">
          <div class="flex items-center gap-3">
            <div
              class="flex size-12 items-center justify-center rounded-full bg-muted text-sm font-semibold"
            >
              {{ auth.displayName.slice(0, 2).toUpperCase() }}
            </div>
            <div class="min-w-0">
              <p class="truncate font-medium">{{ auth.displayName }}</p>
              <p class="truncate text-sm text-muted-foreground">{{ auth.user?.email }}</p>
            </div>
          </div>
          <Separator />
          <dl class="space-y-3 text-sm">
            <div class="flex items-center justify-between gap-4">
              <dt class="text-muted-foreground">Rol</dt>
              <dd>
                <Badge variant="secondary">{{ auth.role ?? '—' }}</Badge>
              </dd>
            </div>
            <div class="flex items-center justify-between gap-4">
              <dt class="text-muted-foreground">Alta</dt>
              <dd>
                {{
                  auth.user
                    ? new Date(auth.user.created_at).toLocaleDateString('es-ES')
                    : '—'
                }}
              </dd>
            </div>
            <div class="flex items-center justify-between gap-4">
              <dt class="text-muted-foreground">Estado</dt>
              <dd>
                <Badge :variant="auth.user?.is_active ? 'outline' : 'destructive'">
                  {{ auth.user?.is_active ? 'Activo' : 'Inactivo' }}
                </Badge>
              </dd>
            </div>
          </dl>
          <div class="flex items-start gap-2 rounded-md border bg-muted/40 p-3 text-xs text-muted-foreground">
            <ShieldCheck class="mt-0.5 size-4 shrink-0" />
            <span>
              Los permisos del rol se aplican en el backend; la interfaz solo oculta acciones no
              autorizadas.
            </span>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle class="text-base">Cambiar contraseña</CardTitle>
          <CardDescription>Requiere la contraseña actual</CardDescription>
        </CardHeader>
        <CardContent>
          <form class="space-y-4" novalidate @submit="onSubmit">
            <div
              v-if="formError"
              class="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive"
            >
              {{ formError }}
            </div>

            <div class="space-y-2">
              <Label for="current_password">Contraseña actual</Label>
              <Input
                id="current_password"
                v-model="currentPassword"
                v-bind="currentPasswordAttrs"
                type="password"
                autocomplete="current-password"
                :aria-invalid="Boolean(errors.current_password)"
              />
              <p v-if="errors.current_password" class="text-xs text-destructive">
                {{ errors.current_password }}
              </p>
            </div>

            <div class="space-y-2">
              <Label for="new_password">Nueva contraseña</Label>
              <Input
                id="new_password"
                v-model="newPassword"
                v-bind="newPasswordAttrs"
                type="password"
                autocomplete="new-password"
                placeholder="Mínimo 8 caracteres"
                :aria-invalid="Boolean(errors.new_password)"
              />
              <p v-if="errors.new_password" class="text-xs text-destructive">
                {{ errors.new_password }}
              </p>
            </div>

            <div class="space-y-2">
              <Label for="confirm_password">Confirmar contraseña</Label>
              <Input
                id="confirm_password"
                v-model="confirmPassword"
                v-bind="confirmPasswordAttrs"
                type="password"
                autocomplete="new-password"
                :aria-invalid="Boolean(errors.confirm_password)"
              />
              <p v-if="errors.confirm_password" class="text-xs text-destructive">
                {{ errors.confirm_password }}
              </p>
            </div>

            <Button type="submit" :disabled="saving">
              <KeyRound class="size-4" />
              {{ saving ? 'Guardando...' : 'Actualizar contraseña' }}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  </div>
</template>
