/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

// 開発中は /api を Django に転送する（ブラウザから見て同じ場所になり、Cookie や CORS で悩まない）
const apiProxy = { '/api': 'http://localhost:8000' }

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      // 新しい版を公開したら、次に開いたときに自動で入れ替える
      registerType: 'autoUpdate',
      includeAssets: ['favicon.svg', 'apple-touch-icon-180x180.png'],
      manifest: {
        name: 'Studia',
        short_name: 'Studia',
        description: 'テスト勉強のための、単元ごとの学習ページ',
        lang: 'ja',
        start_url: '/',
        scope: '/',
        display: 'standalone',
        background_color: '#ffffff',
        theme_color: '#ffffff',
        icons: [
          { src: 'pwa-192x192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
          { src: 'pwa-512x512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
          {
            src: 'maskable-icon-512x512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable',
          },
        ],
      },
      workbox: {
        // キャッシュするのは画面のファイル（HTML、JS、CSS、フォント、アイコン）だけ。
        // API の応答と図の画像はキャッシュしない（ログアウト後や、別の人が同じ端末を使ったときに残さない）
        globPatterns: ['**/*.{html,js,css,woff2,svg,png}'],
        navigateFallback: '/index.html',
        navigateFallbackDenylist: [/^\/api\//, /^\/admin\//, /^\/static\//, /^\/media\//],
        cleanupOutdatedCaches: true,
      },
    }),
  ],
  server: { proxy: apiProxy },
  // npm run preview（本番と同じ形にまとめたもの）でも API を使えるようにする
  preview: { proxy: apiProxy },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    // 数式（KaTeX）を描くテストは、PC が重いと既定の 5 秒を超えることがあるので延ばす
    testTimeout: 15_000,
    css: { modules: { classNameStrategy: 'non-scoped' } },
  },
})
