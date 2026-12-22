import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  return {
    plugins: [react()],
    build: { outDir: 'dist', emptyOutDir: true },   // delete the old build before writing a new one
    server: {
      port: Number(env.VITE_DEV_PORT || 5173),
      // Local development only: calls to /api go to the Python backend.
      proxy: { '/api': env.VITE_DEV_PROXY_TARGET || 'http://127.0.0.1:8000' },
    },
  }
})
