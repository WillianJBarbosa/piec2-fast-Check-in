const KEY = 'fc_auth';
export const getAuth = () => JSON.parse(sessionStorage.getItem(KEY) || 'null');
export const setAuth = (a) => (a ? sessionStorage.setItem(KEY, JSON.stringify(a)) : sessionStorage.removeItem(KEY));
export const lista = (x) => (Array.isArray(x) ? x : x?.content ?? []);
export const data = (d) => (d ? d.split('-').reverse().join('/') : '');

// Modo demonstração (npm run demo): em vez da API Java, usa uma API falsa em memória (src/demo.js).
// O `vite --mode demo` já define MODE = 'demo', então não precisa de arquivo .env.
export const DEMO = import.meta.env?.VITE_DEMO === '1' || import.meta.env?.MODE === 'demo';
// Endereço do site de apresentação (botão "Voltar ao site"). Em outro endereço, defina VITE_URL_SITE num arquivo .env.
export const URL_SITE = import.meta.env?.VITE_URL_SITE || 'http://localhost:5175';

const SEM_API = 'Não consegui falar com a API. Confira se ela está ligada (porta 8080) e se o banco de dados está no ar.';

export async function api(path, { method = 'GET', body } = {}) {
  if (DEMO) {
    const { demoApi } = await import('./demo.js');
    return demoApi(path, { method, body });
  }
  const auth = getAuth();
  let r;
  try {
    r = await fetch('/api/v1' + path, {
      method,
      headers: { 'Content-Type': 'application/json', ...(auth ? { Authorization: `Bearer ${auth.accessToken}` } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw Object.assign(new Error(SEM_API), { status: 0 });
  }
  if (r.status === 401 && path !== '/auth/login') { setAuth(null); location.reload(); }
  const texto = await r.text();
  let corpo = null;
  try { corpo = texto ? JSON.parse(texto) : null; } catch { /* resposta sem JSON */ }
  // Erro do servidor sem corpo JSON: quase sempre é a API desligada (o proxy do Vite responde 500 vazio).
  if (!r.ok && corpo === null && r.status >= 500) throw Object.assign(new Error(SEM_API), { status: r.status });
  if (!r.ok) {
    const msg = corpo?.message || corpo?.detail || corpo?.error
      || (r.status === 403 ? 'Seu perfil não tem permissão para esta ação.' : `Erro ${r.status}`);
    throw Object.assign(new Error(msg), { status: r.status });
  }
  return corpo;
}
