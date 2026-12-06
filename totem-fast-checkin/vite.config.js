import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// /api vai para a API Java (que chama o serviço de OCR por conta própria).
// TOTEM_HTTPS=1 (definido por iniciar-tablet.bat) serve o totem em HTTPS com certificado próprio: o navegador do tablet
// só libera a câmera em HTTPS ou localhost, e o tablet acessa por https://IP-do-computador:5174.
export default defineConfig(async () => {
  const plugins = [react()];
  if (process.env.TOTEM_HTTPS === '1') plugins.push((await import('@vitejs/plugin-basic-ssl')).default());
  return { plugins, server: { proxy: { '/api': 'http://localhost:8080' } } };
});
