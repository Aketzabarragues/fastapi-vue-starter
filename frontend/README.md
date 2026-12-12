# frontend

SPA Vue 3 + TypeScript de la plantilla `fastapi-vue-starter`.

```bash
npm install
npm run dev        # servidor de desarrollo en :5173 (proxy a :8000)
npm run type-check # vue-tsc en modo estricto
npm test           # tests del frontend con vitest
npm run build      # compila hacia ../backend/static
```

La paleta usa los tokens zinc oficiales de shadcn. Las primitivas de `src/components/ui/`
se gestionan con la CLI de shadcn-vue:

```bash
npx shadcn-vue@latest add <componente>
```
