import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

const server = 'http://127.0.0.1:8710';

export default defineConfig({
  // Relative paths, so the built page also works in a subfolder of any web server.
  base: './',
  plugins: [react()],
  server: { proxy: { '/api': server, '/data': server } },
  test: { environment: 'jsdom' },
});
