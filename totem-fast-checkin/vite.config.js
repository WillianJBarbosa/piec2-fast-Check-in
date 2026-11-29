import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// /api vai para a API Java (que chama o serviço de OCR por conta própria).
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://localhost:8080' } },
});
