import process from 'node:process'
import react from '@vitejs/plugin-react-swc'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // The browser talks only to this server, which passes API requests on to
    // Django. So the app works on any port and needs no CORS setup.
    proxy: {
      '/api': {
        target: process.env.BACKEND_URL || 'http://127.0.0.1:8000',
        configure: (proxy) => {
          // Answer 502 while Django is not running.
          proxy.on('error', (_error, _request, response) => response.writeHead?.(502).end())
        },
      },
    },
  },
})
