import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
    plugins: [react()],
    server: {
        port: 5173,
        proxy: {
            '/generate': {
                target: 'http://127.0.0.1:8125',
                changeOrigin: true,
            },
        },
    },
})
