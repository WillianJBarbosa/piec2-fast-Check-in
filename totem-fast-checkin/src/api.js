let token;

const SEM_REDE = 'Não consegui falar com o sistema do hotel. Procure a recepção.';
const DEMOROU = 'O sistema demorou demais para responder. Tente de novo ou procure a recepção.';

// fetch com limite de tempo e mensagem clara quando a API está desligada (em vez de "Failed to fetch").
async function pedir(url, opcoes, limiteMs = 20000) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), limiteMs);
  try {
    return await fetch(url, { ...opcoes, signal: ctl.signal });
  } catch (e) {
    const demorou = e?.name === 'AbortError';
    throw Object.assign(new Error(demorou ? DEMOROU : SEM_REDE), { status: 0, demorou });
  } finally { clearTimeout(t); }
}

async function entrar() {
  const r = await pedir('/api/v1/auth/login', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: import.meta.env.VITE_TOTEM_USER, password: import.meta.env.VITE_TOTEM_PASS }),
  });
  if (r.status >= 500) throw Object.assign(new Error(SEM_REDE), { status: r.status });
  if (!r.ok) throw new Error('O totem está sem acesso ao sistema. Procure a recepção.');
  token = (await r.json()).accessToken;
}

// Pedido já com o login do totem. Se a sessão venceu (401), entra de novo e repete uma vez.
async function autenticado(url, { headers = {}, ...resto }, limiteMs) {
  if (!token) await entrar();
  const com = () => pedir(url, { ...resto, headers: { ...headers, Authorization: 'Bearer ' + token } }, limiteMs);
  let r = await com();
  if (r.status === 401) {
    token = null; await entrar();
    r = await com();
    if (r.status === 401) { token = null; throw new Error('A sessão do totem expirou. Tente de novo.'); }
  }
  return r;
}

// `limite` (ms) é o tempo máximo de espera. A comparação do rosto passa um limite maior: na primeira vez do dia o
// serviço facial carrega o modelo e demora bem mais que um pedido comum.
export async function api(path, { method = 'GET', body, limite } = {}) {
  const r = await autenticado('/api/v1' + path, {
    method, headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  }, limite);
  const texto = await r.text();
  let corpo = null;
  try { corpo = texto ? JSON.parse(texto) : null; } catch { /* sem JSON */ }
  if (!r.ok) {
    // 5xx sem mensagem = API desligada atrás do proxy do Vite.
    if (r.status >= 500 && !corpo?.message && !corpo?.detail) throw Object.assign(new Error(SEM_REDE), { status: r.status });
    throw Object.assign(new Error(corpo?.message || corpo?.detail || `Erro ${r.status}`), { status: r.status });
  }
  return corpo;
}

// Check-in pela foto do documento (M15): a API chama o OCR, cria o hóspede e a ficha pendente.
// A imagem fica só na memória e não é guardada. A primeira leitura do dia pode levar um minuto: limite de 150 s.
export async function enviarDocumento(stayId, blob) {
  const r = await autenticado(`/api/v1/fnrh-registrations/from-document?stayId=${stayId}&consentAccepted=true`, {
    method: 'POST', headers: { 'Content-Type': 'image/jpeg' }, body: blob,
  }, 150000);
  const j = await r.json().catch(() => null);
  if (!r.ok) {
    if (r.status >= 500 && !j?.message) throw Object.assign(new Error(SEM_REDE), { status: r.status });
    const detalhes = j?.details ?? [];
    throw Object.assign(new Error(j?.message || `Erro ${r.status}`), {
      codigo: (detalhes.find((d) => d.startsWith('codigo: ')) || '').slice(8),
      faltou: detalhes.filter((d) => d.startsWith('campo não lido: ')).map((d) => d.slice(16)),
      // campos que o OCR conseguiu ler num documento incompleto (só na memória, para pré-preencher)
      parcial: j?.partial ?? {},
    });
  }
  return j;
}

// Imagem como Base64 puro (sem "data:"), só na memória, para a comparação facial (M17).
export const paraBase64 = (blob) => new Promise((ok, falha) => {
  const r = new FileReader();
  r.onload = () => ok(String(r.result).split(',')[1] ?? '');
  r.onerror = () => falha(new Error('Não foi possível ler a imagem.'));
  r.readAsDataURL(blob);
});

// Texto curto para a recepção quando a comparação do rosto não deu. As mensagens da API falam com o hóspede
// ("Tente de novo"); aqui o leitor é o atendente, então dizemos o que aconteceu e o que fazer.
export function resumoDaFalhaDoRosto(e) {
  const m = String(e?.message ?? '').toLowerCase();
  if (e?.status === 413 || e?.status === 422) return e?.message || 'a foto do rosto não pôde ser lida';
  if (m.includes('ocupado')) return 'o serviço facial estava ocupado com outras comparações';
  if (m.includes('falar com o sistema')) return 'o totem não conseguiu falar com a API do hotel';
  if (e?.demorou || e?.status === 504 || m.includes('demor')) return 'o serviço facial demorou demais para responder';
  if (e?.status === 503 || m.includes('não está disponível')) return 'o serviço facial não está respondendo (desligado ou iniciando)';
  return e?.message || 'falha desconhecida';
}
