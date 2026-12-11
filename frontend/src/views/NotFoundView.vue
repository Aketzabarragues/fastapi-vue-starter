<script setup lang="ts">
import { Button } from '@/components/ui/button'
</script>

<template>
  <div class="flex min-h-screen flex-col items-center justify-center gap-4 bg-background p-6 text-center">
    <p class="text-6xl font-semibold tracking-tight text-muted-foreground">404</p>
    <div>
      <h1 class="text-lg font-semibold">Página no encontrada</h1>
      <p class="text-sm text-muted-foreground">
        La ruta solicitada no existe en la aplicación.
      </p>
    </div>
    <Button as-child>
      <RouterLink to="/">Volver al panel</RouterLink>
    </Button>
  </div>
</template>
