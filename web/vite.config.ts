import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

const server = 'http://127.0.0.1:8710';

export default defineConfig({
  // Relative paths, so the built page also works in a subfolder of any web server.
  base: './',
  plugins: [react()],
  // A published build must hold the licenses of what is in it. The font's is in `public`.
  build: { license: { fileName: 'licenses/packages.md' } },
  // The ability list lies next to the Python code, which reads it too.
  server: { proxy: { '/api': server, '/data': server }, fs: { allow: ['.', '../src/cloudvision/abilities.json'] } },
  // One test plays 30 seconds of a round frame by frame. The default limit of 5 seconds is too short for that on a busy computer.
  test: { environment: 'jsdom', setupFiles: './src/testing.setup.ts', testTimeout: 30_000 },
});
