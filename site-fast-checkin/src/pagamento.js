// Funções puras do formulário de cartão. Os dados do cartão só existem na memória da página:
// não são gravados, não vão para a URL, nem para o console, nem para nenhum servidor.

export const soDigitos = (t) => (t || '').replace(/\D/g, '');
const ehAmex = (d) => /^3[47]/.test(d);

export function formatarNumero(texto) {
  let d = soDigitos(texto);
  if (ehAmex(d)) {
    d = d.slice(0, 15);
    return [d.slice(0, 4), d.slice(4, 10), d.slice(10, 15)].filter(Boolean).join(' ');
  }
  d = d.slice(0, 19);
  return d.replace(/(.{4})/g, '$1 ').trim();
}

export function formatarValidade(texto) {
  let d = soDigitos(texto);
  if (d.length && d[0] > '1') d = `0${d}`;
  d = d.slice(0, 4);
  return d.length <= 2 ? d : `${d.slice(0, 2)}/${d.slice(2)}`;
}

export function luhn(digitos) {
  let soma = 0;
  let dobrar = false;
  for (let i = digitos.length - 1; i >= 0; i -= 1) {
    let n = Number(digitos[i]);
    if (dobrar) {
      n *= 2;
      if (n > 9) n -= 9;
    }
    soma += n;
    dobrar = !dobrar;
  }
  return soma % 10 === 0;
}

export function validarNumero(texto) {
  const d = soDigitos(texto);
  if (!d) return 'Informe o número do cartão.';
  const tamanhoOk = ehAmex(d) ? d.length === 15 : d.length >= 13 && d.length <= 19;
  if (!tamanhoOk || !luhn(d)) return 'Número de cartão inválido.';
  return '';
}

export function validarValidade(texto, agora = new Date()) {
  if (!texto) return 'Informe a validade.';
  const m = /^(\d{2})\/(\d{2})$/.exec(texto);
  if (!m) return 'Use o formato MM/AA.';
  const mes = Number(m[1]);
  const ano = 2000 + Number(m[2]);
  if (mes < 1 || mes > 12) return 'Mês inválido.';
  const venceEm = new Date(ano, mes, 1); // primeiro dia do mês seguinte
  if (venceEm <= agora) return 'Cartão vencido.';
  if (ano > agora.getFullYear() + 20) return 'Validade inválida.';
  return '';
}

export function validarCvv(texto, numero) {
  const d = soDigitos(texto);
  if (!d) return 'Informe o código de segurança.';
  const esperado = ehAmex(soDigitos(numero)) ? 4 : 3;
  if (d.length !== esperado) return `O código tem ${esperado} dígitos.`;
  return '';
}

export function validarNome(texto) {
  const t = (texto || '').trim();
  if (!t) return 'Informe o nome como está no cartão.';
  if (t.length < 3 || !/^[\p{L}][\p{L}\s.'-]+$/u.test(t)) return 'Use só letras no nome.';
  return '';
}

export function validar(dados, agora = new Date()) {
  const erros = {
    nome: validarNome(dados.nome),
    numero: validarNumero(dados.numero),
    validade: validarValidade(dados.validade, agora),
    cvv: validarCvv(dados.cvv, dados.numero),
  };
  return Object.fromEntries(Object.entries(erros).filter(([, v]) => v));
}

export const ultimos4 = (numero) => soDigitos(numero).slice(-4);

// Cartão de TESTE (número público de exemplo de gateways de pagamento). Não é um cartão real.
export function cartaoDeTeste(agora = new Date()) {
  const aa = String((agora.getFullYear() + 4) % 100).padStart(2, '0');
  return { nome: 'TESTE FAST CHECK-IN', numero: '4242 4242 4242 4242', validade: `12/${aa}`, cvv: '123' };
}
