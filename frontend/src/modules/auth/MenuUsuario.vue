<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { LogOut, UserRound } from 'lucide-vue-next'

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
import { useAuthStore } from '@/modules/auth/store'

const router = useRouter()
const auth = useAuthStore()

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
</template>
