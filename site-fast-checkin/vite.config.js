import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// O proxy envia /api para a API Java (usado pelo cadastro) e evita problemas de CORS.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://localhost:8080' } },
});
