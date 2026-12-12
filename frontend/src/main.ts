import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import { MODULOS } from '@/modules'
import { router } from './router'
import './style.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)

// Arranque de módulos en serie antes de montar (auth registra aquí la renovación
// de sesión); un iniciar() que falla se reporta y no impide montar la app.
for (const modulo of MODULOS) {
  try {
    await modulo.iniciar?.()
  } catch (error) {
    console.error(`Error al iniciar el módulo "${modulo.nombre}":`, error)
  }
}

app.mount('#app')