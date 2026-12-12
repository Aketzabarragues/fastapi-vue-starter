<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { AlertCircle, Loader2 } from 'lucide-vue-next'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ApiError } from '@/lib/api'
import { useAuthStore } from '@/modules/auth/store'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const serverError = ref<string | null>(null)

const schema = toTypedSchema(
  z.object({
    email: z.string().min(1, 'El correo es obligatorio').email('Correo no válido'),
    password: z.string().min(1, 'La contraseña es obligatoria'),
  }),
)

const { handleSubmit, defineField, errors } = useForm({
  validationSchema: schema,
  initialValues: { email: '', password: '' },
})

const [email, emailAttrs] = defineField('email')
const [password, passwordAttrs] = defineField('password')

const onSubmit = handleSubmit(async (values) => {
  serverError.value = null
  try {
    await auth.login(values.email, values.password)
    const redirect = route.query.redirect
    await router.push(typeof redirect === 'string' ? redirect : '/')
  } catch (error) {
    serverError.value =
      error instanceof ApiError ? error.message : 'No se pudo iniciar sesión'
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
        <h1 class="text-xl font-semibold tracking-tight">FastAPI Vue Starter</h1>
        <p class="mt-1 text-sm text-muted-foreground">Acceso al panel de administración</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle class="text-base">Iniciar sesión</CardTitle>
          <CardDescription>Introduce tus credenciales para continuar</CardDescription>
        </CardHeader>
        <CardContent>
          <form class="space-y-4" novalidate @submit="onSubmit">
            <div
              v-if="serverError"
              class="flex items-start gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive"
            >
              <AlertCircle class="mt-0.5 size-4 shrink-0" />
              <span>{{ serverError }}</span>
            </div>

            <div class="space-y-2">
              <Label for="email">Correo electrónico</Label>
              <Input
                id="email"
                v-model="email"
                v-bind="emailAttrs"
                type="email"
                autocomplete="username"
                placeholder="admin@example.com"
                :aria-invalid="Boolean(errors.email)"
              />
              <p v-if="errors.email" class="text-xs text-destructive">{{ errors.email }}</p>
            </div>

            <div class="space-y-2">
              <div class="flex items-center justify-between">
                <Label for="password">Contraseña</Label>
                <RouterLink
                  to="/forgot-password"
                  class="text-xs text-muted-foreground underline-offset-4 hover:underline"
                >
                  ¿Olvidaste tu contraseña?
                </RouterLink>
              </div>
              <Input
                id="password"
                v-model="password"
                v-bind="passwordAttrs"
                type="password"
                autocomplete="current-password"
                placeholder="••••••••"
                :aria-invalid="Boolean(errors.password)"
              />
              <p v-if="errors.password" class="text-xs text-destructive">{{ errors.password }}</p>
            </div>

            <Button type="submit" class="w-full" :disabled="auth.loading">
              <Loader2 v-if="auth.loading" class="size-4 animate-spin" />
              {{ auth.loading ? 'Entrando...' : 'Entrar' }}
            </Button>
          </form>
        </CardContent>
      </Card>

      <p class="mt-6 text-center text-xs text-muted-foreground">
        Variables de entorno en <code class="rounded bg-muted px-1 py-0.5">.env</code>
      </p>
    </div>
  </div>
</template>
