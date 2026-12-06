// Conversa do site com a API Java. Em desenvolvimento o Vite envia /api para http://localhost:8080 (vite.config.js).
// Com a API em outro endereço, defina VITE_URL_API num arquivo .env desta pasta (ex.: https://api.seu-hotel.com).
const BASE = import.meta.env?.VITE_URL_API || '';

function falha(status, message) {
  return Object.assign(new Error(message), { status });
}

// Cria a conta de quem se cadastrou (POST /api/v1/auth/signup). Devolve { username, role, plan }.
// Lança um erro com .status (409 = usuário ou e-mail já existe, 0 = API fora do ar) e .message pronta para mostrar.
export async function criarConta(corpo) {
  let resposta;
  try {
    resposta = await fetch(`${BASE}/api/v1/auth/signup`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(corpo),
    });
  } catch {
    throw falha(0, 'Não consegui falar com o servidor. Confira se a API está ligada (iniciar.bat) e tente de novo.');
  }
  if (resposta.ok) return resposta.json();

  let mensagem = 'Não foi possível criar a conta agora. Tente de novo.';
  try {
    const erro = await resposta.json();
    const detalhes = (erro.details || []).map((d) => d.replace(/^[^:]+:\s*/, ''));
    if (detalhes.length > 0) mensagem = detalhes.join(' ');
    else if (erro.message) mensagem = erro.message;
  } catch {
    // resposta sem JSON: fica a mensagem padrão
  }
  throw falha(resposta.status, mensagem);
}
