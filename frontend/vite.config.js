import { fileURLToPath, URL } from 'node:url'
import { TDesignResolver } from '@tdesign-vue-next/auto-import-resolver'
import vue from '@vitejs/plugin-vue'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { defineConfig } from 'vite'
import vueDevTools from 'vite-plugin-vue-devtools'

const tdesign = TDesignResolver({ library: 'vue-next', resolveIcons: true })
const proxy = { '/api': 'http://127.0.0.1:8000' }

export default defineConfig({
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  plugins: [
    vue(),
    vueDevTools(),
    AutoImport({ resolvers: tdesign, dts: false }),
    Components({ resolvers: tdesign, dirs: [], dts: false }),
  ],
  server: { proxy },
  preview: { proxy },
})
