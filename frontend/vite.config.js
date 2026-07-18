import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Standard Vite + React setup. Nothing project-specific needed here since
// all backend URL config lives in .env (VITE_API_BASE_URL), not here.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
  },
})
