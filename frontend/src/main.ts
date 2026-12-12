import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import { MODULOS } from '@/modules'
import { router } from './router'
import './style.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)

// Arranque de módulos antes de montar: auth registra aquí la renovación de sesión.
for (const modulo of MODULOS) {
  void modulo.iniciar?.()
}

app.mount('#app')