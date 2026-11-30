import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

const API = 'http://127.0.0.1:8000'
const ROTAS = ['/auth', '/automacoes', '/caged', '/cempre', '/rfb', '/ibge', '/perguntar']

export default defineConfig({
  base: '/painel/',
  plugins: [react()],
  server: {
    // Mantém o Host do navegador: a API confere Origin contra Host
    proxy: Object.fromEntries(ROTAS.map((rota) => [rota, { target: API, changeOrigin: false }])),
  },
  test: { environment: 'jsdom', restoreMocks: true },
})
