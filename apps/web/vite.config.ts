/// <reference types="vitest/config" />
import { fileURLToPath, URL } from 'node:url';

import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const r = (p: string) => fileURLToPath(new URL(p, import.meta.url));

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@epicare/api-types': r('../../packages/api-types/src/index.ts'),
      '@': r('./src'),
    },
  },
  server: {
    host: true,
    port: 5173,
    strictPort: true,
    // Docker Desktop bind mounts (Windows/macOS) don't emit fs events.
    watch: process.env.WATCH_POLLING === 'true' ? { usePolling: true, interval: 300 } : undefined,
    fs: { allow: [r('../..')] },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./vitest.setup.ts'],
    include: ['src/**/*.test.{ts,tsx}'],
    css: false,
    env: { VITE_API_BASE_URL: 'http://api.test' },
  },
});
