// Cadastro de quem vai usar o painel. Os dados só existem na memória da página (nada vai para a URL, para o
// armazenamento do navegador ou para o console) e só saem daqui no fim do pagamento, quando a conta é criada na API.
// A senha é apagada junto (limpar). Atualizar a página apaga tudo e o cadastro recomeça.

export const LIMITES = { usuarioMin: 3, usuarioMax: 60, senhaMin: 8, senhaMax: 72 };

export const VAZIO = { nome: '', email: '', usuario: '', senha: '', confirmacao: '', aceite: false };

let guardado = null;

export const guardar = (dados) => {
  guardado = { ...dados };
};
export const obter = () => guardado;
export const limpar = () => {
  guardado = null;
};
export const cadastroFeito = () => guardado !== null;

export function validarNome(texto) {
  const t = (texto || '').trim().replace(/\s+/g, ' ');
  if (!t) return 'Informe o seu nome completo.';
  if (t.length < 3) return 'O nome deve ter pelo menos 3 letras.';
  if (t.length > 120) return 'O nome é longo demais.';
  return '';
}

export function validarEmail(texto) {
  const t = (texto || '').trim();
  if (!t) return 'Informe o seu e-mail.';
  if (t.length > 160 || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(t)) return 'E-mail inválido.';
  return '';
}

export function validarUsuario(texto) {
  const t = (texto || '').trim();
  if (!t) return 'Escolha um usuário para entrar no painel.';
  if (t.length < LIMITES.usuarioMin || t.length > LIMITES.usuarioMax) {
    return `O usuário deve ter entre ${LIMITES.usuarioMin} e ${LIMITES.usuarioMax} caracteres.`;
  }
  if (!/^[A-Za-z0-9._-]+$/.test(t)) return 'Use só letras, números, ponto, hífen e sublinhado (sem espaços nem acentos).';
  return '';
}

export function validarSenha(texto) {
  const t = texto || '';
  if (!t) return 'Escolha uma senha.';
  if (t.length < LIMITES.senhaMin) return `A senha deve ter pelo menos ${LIMITES.senhaMin} caracteres.`;
  if (t.length > LIMITES.senhaMax) return `A senha deve ter no máximo ${LIMITES.senhaMax} caracteres.`;
  return '';
}

export function validarConfirmacao(senha, confirmacao) {
  if (!confirmacao) return 'Repita a senha.';
  if (senha !== confirmacao) return 'As senhas não são iguais.';
  return '';
}

export function validar(dados) {
  const erros = {
    nome: validarNome(dados.nome),
    email: validarEmail(dados.email),
    usuario: validarUsuario(dados.usuario),
    senha: validarSenha(dados.senha),
    confirmacao: validarConfirmacao(dados.senha, dados.confirmacao),
    aceite: dados.aceite === true ? '' : 'Para continuar, aceite o uso dos dados.',
  };
  return Object.fromEntries(Object.entries(erros).filter(([, v]) => v));
}

// Corpo do pedido de cadastro da API. Só o plano e os dados da conta: o cartão nunca vai para a API.
export function paraApi(dados, plano) {
  return {
    fullName: dados.nome.trim().replace(/\s+/g, ' '),
    email: dados.email.trim().toLowerCase(),
    username: dados.usuario.trim().toLowerCase(),
    password: dados.senha,
    plan: plano,
    acceptedTerms: dados.aceite === true,
  };
}
