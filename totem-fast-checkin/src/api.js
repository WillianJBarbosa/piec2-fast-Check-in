let token;
async function entrar() {
  const r = await fetch('/api/v1/auth/login', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: import.meta.env.VITE_TOTEM_USER, password: import.meta.env.VITE_TOTEM_PASS }),
  });
  if (!r.ok) throw new Error('O totem está sem acesso ao sistema. Procure a recepção.');
  token = (await r.json()).accessToken;
}

export async function api(path, { method = 'GET', body } = {}) {
  if (!token) await entrar();
  const r = await fetch('/api/v1' + path, {
    method, headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + token },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (r.status === 401) { token = null; throw new Error('A sessão do totem expirou. Tente de novo.'); }
  const texto = await r.text();
  let corpo = null;
  try { corpo = texto ? JSON.parse(texto) : null; } catch { /* sem JSON */ }
  if (!r.ok) throw new Error(corpo?.message || corpo?.detail || `Erro ${r.status}`);
  return corpo;
}

// Check-in pela foto do documento (M15): a API chama o OCR, cria o hóspede e a ficha pendente.
// A imagem fica só na memória e não é guardada.
export async function enviarDocumento(stayId, blob) {
  if (!token) await entrar();
  const r = await fetch(`/api/v1/fnrh-registrations/from-document?stayId=${stayId}&consentAccepted=true`, {
    method: 'POST', headers: { 'Content-Type': 'image/jpeg', Authorization: 'Bearer ' + token }, body: blob,
  });
  if (r.status === 401) { token = null; throw new Error('A sessão do totem expirou. Tente de novo.'); }
  const j = await r.json().catch(() => null);
  if (!r.ok) {
    const detalhes = j?.details ?? [];
    throw Object.assign(new Error(j?.message || `Erro ${r.status}`), {
      codigo: (detalhes.find((d) => d.startsWith('codigo: ')) || '').slice(8),
      faltou: detalhes.filter((d) => d.startsWith('campo não lido: ')).map((d) => d.slice(16)),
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
