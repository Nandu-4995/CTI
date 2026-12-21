import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Backend base URL for the dev-server proxy.
// In Docker Compose this is overridden to http://backend:8000.
const backend = process.env.BACKEND_URL || 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    // Allow the sandbox/preview host header (and any LAN host in dev).
    allowedHosts: true,
    proxy: {
      '/api': {
        target: backend,
        changeOrigin: true,
      },
      '/ws': {
        target: backend,
        ws: true,
      },
    },
  },
  preview: {
    host: '0.0.0.0',
    port: 4173,
  },
})
