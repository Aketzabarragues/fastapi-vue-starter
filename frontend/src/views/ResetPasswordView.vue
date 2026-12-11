<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { AlertCircle, CheckCircle2, KeyRound } from 'lucide-vue-next'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { api, ApiError } from '@/lib/api'

const route = useRoute()
const router = useRouter()
const done = ref(false)
const serverError = ref<string | null>(null)

const schema = toTypedSchema(
  z
    .object({
      token: z.string().min(10, 'El token no es válido'),
      new_password: z.string().min(8, 'Mínimo 8 caracteres'),
      confirm_password: z.string().min(1, 'Confirma la contraseña'),
    })
    .refine((data) => data.new_password === data.confirm_password, {
      message: 'Las contraseñas no coinciden',
      path: ['confirm_password'],
    }),
)

const { handleSubmit, defineField, errors } = useForm({
  validationSchema: schema,
  initialValues: {
    token: (route.query.token as string) ?? '',
    new_password: '',
    confirm_password: '',
  },
})

const [token, tokenAttrs] = defineField('token')
const [newPassword, newPasswordAttrs] = defineField('new_password')
const [confirmPassword, confirmPasswordAttrs] = defineField('confirm_password')

const tokenFromQuery = computed(() => typeof route.query.token === 'string')

const onSubmit = handleSubmit(async (values) => {
  serverError.value = null
  try {
    await api.post('/auth/reset-password', {
      token: values.token,
      new_password: values.new_password,
    })
    done.value = true
    setTimeout(() => router.push('/login'), 2000)
  } catch (error) {
    serverError.value = error instanceof ApiError ? error.message : 'No se pudo restablecer'
  }
})
</script>

<template>
  <div class="flex min-h-screen items-center justify-center bg-background p-6">
    <div class="w-full max-w-sm">
      <div class="mb-8 text-center">
        <div
          class="mx-auto mb-4 flex size-10 items-center justify-center rounded-lg bg-primary text-sm font-bold text-primary-foreground"
        >
          FV
        </div>
        <h1 class="text-xl font-semibold tracking-tight">Restablecer contraseña</h1>
        <p class="mt-1 text-sm text-muted-foreground">Elige una nueva contraseña</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle class="text-base">Nueva contraseña</CardTitle>
          <CardDescription>
            El token de reseteo es de un solo uso y expira tras una hora
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div
            v-if="done"
            class="flex items-start gap-2 rounded-md border border-emerald-500/40 bg-emerald-500/10 p-3 text-sm text-emerald-700 dark:text-emerald-400"
          >
            <CheckCircle2 class="mt-0.5 size-4 shrink-0" />
            <span>Contraseña actualizada. Redirigiendo al inicio de sesión...</span>
          </div>

          <form v-else class="space-y-4" novalidate @submit="onSubmit">
            <div
              v-if="serverError"
              class="flex items-start gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive"
            >
              <AlertCircle class="mt-0.5 size-4 shrink-0" />
              <span>{{ serverError }}</span>
            </div>

            <div class="space-y-2">
              <Label for="token">Token de reseteo</Label>
              <Input
                id="token"
                v-model="token"
                v-bind="tokenAttrs"
                autocomplete="off"
                :placeholder="tokenFromQuery ? 'Token recibido por correo' : 'Pega aquí el token'"
                :aria-invalid="Boolean(errors.token)"
              />
              <p v-if="errors.token" class="text-xs text-destructive">{{ errors.token }}</p>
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

            <Button type="submit" class="w-full">
              <KeyRound class="size-4" />
              Restablecer contraseña
            </Button>
          </form>

          <Button variant="ghost" size="sm" class="mt-4 w-full" as-child>
            <RouterLink to="/login">Volver al inicio de sesión</RouterLink>
          </Button>
        </CardContent>
      </Card>
    </div>
  </div>
</template>
