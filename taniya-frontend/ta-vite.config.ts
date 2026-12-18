import { renameSync } from 'node:fs'
import { resolve } from 'node:path'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', 'VITE_')
  const apiTarget = env.VITE_STRUCTURAL_API_TARGET || 'http://127.0.0.1:8002'

  return {
    plugins: [
      react(),
      {
        name: 'ta-index-entry',
        configureServer(server) {
          server.middlewares.use((request, _response, next) => {
            if (request.url === '/') request.url = '/ta-index.html'
            next()
          })
        },
        writeBundle(options) {
          const outputDirectory = options.dir ?? 'dist'
          renameSync(
            resolve(outputDirectory, 'ta-index.html'),
            resolve(outputDirectory, 'index.html'),
          )
        },
      },
    ],
    publicDir: 'ta-public',
    build: {
      rollupOptions: {
        input: 'ta-index.html',
      },
    },
    server: {
      host: '0.0.0.0',
      proxy: {
        '/api': {
          target: apiTarget,
          changeOrigin: true,
        },
      },
    },
  }
})
