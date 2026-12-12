<script setup lang="ts">
import { ref } from 'vue'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { AlertCircle, CheckCircle2, Mail } from 'lucide-vue-next'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { api, ApiError } from '@/lib/api'

const sent = ref(false)
const serverError = ref<string | null>(null)

const schema = toTypedSchema(
  z.object({
    email: z.string().min(1, 'El correo es obligatorio').email('Correo no válido'),
  }),
)

const { handleSubmit, defineField, errors, resetForm } = useForm({
  validationSchema: schema,
  initialValues: { email: '' },
})

const [email, emailAttrs] = defineField('email')

const onSubmit = handleSubmit(async (values) => {
  serverError.value = null
  sent.value = false
  try {
    await api.post('/auth/forgot-password', { email: values.email })
    sent.value = true
    resetForm()
  } catch (error) {
    serverError.value = error instanceof ApiError ? error.message : 'No se pudo enviar la solicitud'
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
        <h1 class="text-xl font-semibold tracking-tight">Recuperar contraseña</h1>
        <p class="mt-1 text-sm text-muted-foreground">
          Te enviaremos un enlace para restablecerla
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle class="text-base">Correo electrónico</CardTitle>
          <CardDescription>
            Si el correo está registrado, recibirás las instrucciones de reseteo
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div
            v-if="sent"
            class="flex items-start gap-2 rounded-md border border-emerald-500/40 bg-emerald-500/10 p-3 text-sm text-emerald-700 dark:text-emerald-400"
          >
            <CheckCircle2 class="mt-0.5 size-4 shrink-0" />
            <span>Si el correo está registrado, recibirás las instrucciones en breve.</span>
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
              <Label for="email">Correo electrónico</Label>
              <Input
                id="email"
                v-model="email"
                v-bind="emailAttrs"
                type="email"
                autocomplete="email"
                placeholder="admin@example.com"
                :aria-invalid="Boolean(errors.email)"
              />
              <p v-if="errors.email" class="text-xs text-destructive">{{ errors.email }}</p>
            </div>

            <Button type="submit" class="w-full">
              <Mail class="size-4" />
              Enviar instrucciones
            </Button>
          </form>

          <Button variant="ghost" size="sm" class="mt-4 w-full" as-child>
            <RouterLink to="/login">Volver al inicio de sesión</RouterLink>
          </Button>
        </CardContent>
      </Card>

      <p v-if="!sent" class="mt-6 text-center text-xs text-muted-foreground">
        Sin SMTP configurado, un administrador genera el token de reseteo.
      </p>
    </div>
  </div>
</template>
