/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// A relative base and hash routing let FastAPI serve the bundle from any path.
export default defineConfig({
  base: './',
  plugins: [react(), tailwindcss()],
  server: { port: 5180, proxy: { '/api': { target: 'http://127.0.0.1:8522', rewrite: (p) => '/streetwater' + p } } },
  build: { outDir: 'dist', chunkSizeWarningLimit: 1500 },
  test: { environment: 'jsdom', setupFiles: ['./src/test/setup.ts'], include: ['src/**/*.test.{ts,tsx}'], css: false },
})
