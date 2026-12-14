import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  // A production build without these would quietly call localhost on the visitor's own computer. Stop the build instead.
  if (mode === 'production') {
    const env = loadEnv(mode, process.cwd(), 'VITE_')
    for (const key of ['VITE_API_URL', 'VITE_DEMO_FORMS']) {
      if (!env[key]) throw new Error(`${key} is not set. Set it in Vercel's Environment Variables (see DEPLOY.md).`)
    }
  }
  return { plugins: [react()] }
})
