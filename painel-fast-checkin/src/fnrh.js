/*
  Lógica da ficha FNRH completa, sem React (por isso dá para testar com `npm test`):
  lista de sexos, conversão entre o formulário e a API, conferência do que falta,
  montagem da folha para impressão e o gerador de ficha FICTÍCIA para demonstrar o cadastro.

  A residência do hóspede é só o CEP, e da hospedagem só o apartamento. Procedência e destino
  seguem por país, UF e cidade, como na ficha oficial.
*/

// O "Outro" é deste projeto: a FNRH oficial do MTur só tem M e F (veja Sex.java na API).
export const SEXOS = [['F', 'Feminino'], ['M', 'Masculino'], ['O', 'Outro']];
export const SEXO_NOME = Object.fromEntries(SEXOS);

// Mesmas regras da API (GuestController.ProfileRequest): o servidor é quem decide, isto só avisa antes.
export const REGEX_TELEFONE = /^[0-9+()\-\s]{8,20}$/;
export const REGEX_EMAIL = /^[^\s@]+@[^\s@]+$/;
export const REGEX_CEP = /^\d{5}-?\d{3}$/;

const texto = (v) => (typeof v === 'string' ? v.trim() : '');
const soDigitos = (v) => String(v ?? '').replace(/\D/g, '');

/* ---------- formatação ---------- */
// "13000000" -> "13000-000". O que não tem 8 dígitos volta como veio (quem confere é erroPerfil).
export function cepFormatado(v) {
  const d = soDigitos(v);
  return d.length === 8 ? `${d.slice(0, 5)}-${d.slice(5)}` : String(v ?? '').trim();
}

// "12345678909" -> "123.456.789-09". O que não tem 11 dígitos volta como veio.
export function cpfFormatado(v) {
  const d = soDigitos(v);
  return d.length === 11 ? `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6, 9)}-${d.slice(9)}` : String(v ?? '').trim();
}

// "2026-12-06" -> "06/12/2026" (sem passar por Date, para o fuso horário não mexer no dia).
export function dataBr(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso ?? ''));
  return m ? `${m[3]}/${m[2]}/${m[1]}` : '';
}

// { city: 'Recife', state: 'PE', country: 'Brasil' } -> "Recife / PE / Brasil" (só o que existe)
export const lugarTexto = (l) => [l?.city, l?.state, l?.country].map(texto).filter(Boolean).join(' / ');

/* ---------- formulário vazio ---------- */
export const lugarVazio = () => ({ country: '', state: '', city: '' });
export const baseVazia = () => ({ fullName: '', cpf: '', dateOfBirth: '', documentType: 'RG', documentNumber: '' });
export const perfilVazio = () => ({
  sex: '', nationality: '', email: '', phone: '', documentIssuer: '', postalCode: '',
  origin: lugarVazio(), destination: lugarVazio(),
});
export const hospedagemVazia = () => ({ unitNumber: '' });

/* ---------- formulário -> API (só vai o que foi preenchido; a API trata o que falta como vazio) ---------- */
function lugarParaApi(l) {
  const o = {};
  for (const k of ['country', 'state', 'city']) {
    const v = texto(l?.[k]);
    if (v) o[k] = v;
  }
  return Object.keys(o).length ? o : null;
}

export function perfilParaApi(p) {
  const o = {};
  for (const k of ['sex', 'nationality', 'email', 'phone', 'documentIssuer', 'postalCode']) {
    const v = texto(p?.[k]);
    if (v) o[k] = v;
  }
  for (const k of ['origin', 'destination']) {
    const l = lugarParaApi(p?.[k]);
    if (l) o[k] = l;
  }
  return o;
}

export function detalhesParaApi(d) {
  const o = {};
  const uh = texto(d?.unitNumber);
  if (uh) o.unitNumber = uh;
  return o;
}

export const baseParaApi = (b) => ({
  fullName: texto(b.fullName),
  cpf: soDigitos(b.cpf),
  dateOfBirth: b.dateOfBirth,
  documentType: b.documentType,
  documentNumber: texto(b.documentNumber),
});

/* ---------- API -> formulário ---------- */
const lugarDeApi = (l) => ({ country: l?.country ?? '', state: l?.state ?? '', city: l?.city ?? '' });

export const perfilDeApi = (p) => ({
  sex: p?.sex ?? '',
  nationality: p?.nationality ?? '',
  email: p?.email ?? '',
  phone: p?.phone ?? '',
  documentIssuer: p?.documentIssuer ?? '',
  postalCode: p?.postalCode ? cepFormatado(p.postalCode) : '', // a API guarda só os 8 dígitos
  origin: lugarDeApi(p?.origin),
  destination: lugarDeApi(p?.destination),
});

export const hospedagemDeFicha = (f) => ({ unitNumber: f?.unitNumber ?? '' });

/* ---------- conferências ---------- */
// Devolve a primeira mensagem de erro do perfil (ou '' se está bem). Mesmas regras da API.
export function erroPerfil(p) {
  const email = texto(p?.email);
  if (email && !REGEX_EMAIL.test(email)) return 'O e-mail parece inválido.';
  const tel = texto(p?.phone);
  if (tel && !REGEX_TELEFONE.test(tel)) return 'O telefone deve ter de 8 a 20 caracteres, só com números, espaço, +, - e parênteses.';
  const cep = texto(p?.postalCode);
  if (cep && !REGEX_CEP.test(cep)) return 'O CEP deve ter 8 dígitos, como 13000-000.';
  return '';
}

export function erroHospedagem(d) {
  if (texto(d?.unitNumber).length > 20) return 'O apartamento deve ter no máximo 20 caracteres.';
  return '';
}

// O que a ficha ainda não tem. `hospede` é o item de /guests (perfil mascarado), `ficha` o de /fnrh-registrations.
export function faltando(hospede, ficha) {
  const p = hospede?.profile ?? {};
  const lugar = (l) => Boolean(l?.country && l?.city);
  const f = [];
  if (!p.sex) f.push('sexo');
  if (!p.nationality) f.push('nacionalidade');
  if (!p.postalCodeMasked) f.push('CEP');
  if (!lugar(p.origin)) f.push('procedência');
  if (!lugar(p.destination)) f.push('destino');
  if (!ficha?.unitNumber) f.push('apartamento');
  return f;
}

/* ---------- folha para impressão ---------- */
/**
 * Transforma a resposta de GET /fnrh-registrations/{id}/ficha no que a folha mostra, já em texto.
 * Campo sem dado vira '' (a folha desenha uma linha em branco para preencher à mão).
 */
export function dadosDaFolha(f, emitidaEm = new Date()) {
  const perfil = f?.profile ?? {};
  return {
    protocolo: String(f?.id ?? '').slice(0, 8).toUpperCase(),
    emitidaEm: emitidaEm.toLocaleString('pt-BR'),
    hotel: texto(f?.hotelName),
    chegada: dataBr(f?.arrivalDate),
    saida: dataBr(f?.departureDate),
    apartamento: texto(f?.unitNumber),
    nome: texto(f?.fullName),
    cpf: cpfFormatado(f?.cpf),
    nascimento: dataBr(f?.dateOfBirth),
    sexo: perfil.sex ?? '',
    nacionalidade: texto(perfil.nationality),
    tipoDocumento: texto(f?.documentType),
    numeroDocumento: texto(f?.documentNumber),
    orgaoExpedidor: texto(perfil.documentIssuer),
    email: texto(perfil.email),
    telefone: texto(perfil.phone),
    cep: perfil.postalCode ? cepFormatado(perfil.postalCode) : '',
    procedencia: lugarTexto(perfil.origin),
    destino: lugarTexto(perfil.destination),
    situacao: f?.status === 'CONFIRMED' ? 'Confirmada' : 'Pendente de confirmação',
    pms: f?.pmsStatus === 'SENT' ? 'Enviada ao PMS' : 'Não enviada ao PMS',
  };
}

/* ---------- CPF ---------- */
const digitoCpf = (nums) => {
  const peso = nums.length + 1;
  const soma = nums.reduce((s, n, i) => s + n * (peso - i), 0);
  const r = (soma * 10) % 11;
  return r === 10 ? 0 : r;
};

export function cpfValido(cpf) {
  const s = soDigitos(cpf);
  if (s.length !== 11 || /^(\d)\1{10}$/.test(s)) return false;
  const n = s.split('').map(Number);
  return digitoCpf(n.slice(0, 9)) === n[9] && digitoCpf(n.slice(0, 10)) === n[10];
}

// CPF só com os dígitos verificadores certos (passa na conta, mas não é de ninguém de propósito; por acaso pode coincidir com um real).
export function gerarCpf(sorteio = Math.random) {
  let n;
  do { n = Array.from({ length: 9 }, () => Math.floor(sorteio() * 10)); } while (n.every((d) => d === n[0]));
  n.push(digitoCpf(n));
  n.push(digitoCpf(n));
  return n.join('');
}

/* ---------- ficha fictícia ---------- */
const NOMES_F = ['Marina', 'Beatriz', 'Helena', 'Camila', 'Larissa', 'Juliana', 'Fernanda', 'Patrícia', 'Aline', 'Renata'];
const NOMES_M = ['Carlos', 'João', 'Rafael', 'Eduardo', 'Gustavo', 'Marcelo', 'Rodrigo', 'Thiago', 'Felipe', 'André'];
const NOMES_O = ['Alex', 'Sasha', 'Dani', 'Charlie', 'Sam']; // nomes neutros, para a ficha de sexo "Outro" não destoar
const SOBRENOMES = ['Albuquerque', 'Menezes', 'Tavares', 'Siqueira', 'Cavalcanti', 'Ferraz', 'Duarte', 'Nogueira', 'Barbosa', 'Moreira', 'Teixeira', 'Carvalho', 'Pacheco', 'Queiroz'];
const CIDADES = [
  ['São Paulo', 'SP'], ['Rio de Janeiro', 'RJ'], ['Belo Horizonte', 'MG'], ['Curitiba', 'PR'], ['Porto Alegre', 'RS'],
  ['Salvador', 'BA'], ['Recife', 'PE'], ['Fortaleza', 'CE'], ['Florianópolis', 'SC'], ['Brasília', 'DF'], ['Goiânia', 'GO'], ['Belém', 'PA'],
];
const DDDS = ['11', '21', '31', '41', '51', '61', '71', '81', '85'];

const doisDigitos = (n) => String(n).padStart(2, '0');
export const isoData = (d) => `${d.getFullYear()}-${doisDigitos(d.getMonth() + 1)}-${doisDigitos(d.getDate())}`;
const semAcento = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');

/**
 * Monta uma ficha completa com dados inventados. `sorteio` (padrão Math.random) e `hoje` existem para o teste
 * poder repetir o mesmo resultado. Devolve { base, perfil, hospedagem, chegada, saida } já no formato do formulário.
 * E-mail em @example.com (domínio reservado, nunca existe) e documento começando em FICT para ficar óbvio que é de mentira.
 * O CEP é sorteado: pode coincidir com um endereço real, mas não aponta para ninguém.
 */
export function gerarFicticia(sorteio = Math.random, hoje = new Date()) {
  const inteiro = (min, max) => min + Math.floor(sorteio() * (max - min + 1));
  const escolha = (lista) => lista[Math.floor(sorteio() * lista.length)];

  const sex = escolha(['F', 'M', 'F', 'M', 'O']);
  const nome = escolha(sex === 'F' ? NOMES_F : sex === 'M' ? NOMES_M : NOMES_O);
  const s1 = escolha(SOBRENOMES);
  let s2 = escolha(SOBRENOMES);
  while (s2 === s1) s2 = escolha(SOBRENOMES);

  const idade = inteiro(19, 69);
  const nascimento = new Date(hoje.getFullYear() - idade, inteiro(0, 11), inteiro(1, 28));

  const cidades = [...CIDADES];
  const sortearCidade = () => {
    const [city, state] = cidades.splice(Math.floor(sorteio() * cidades.length), 1)[0];
    return { country: 'Brasil', state, city };
  };
  const residencia = sortearCidade(); // só dá o estado do órgão expedidor; a ficha guarda apenas o CEP
  const origin = sortearCidade();
  const destination = sortearCidade();

  const documentType = escolha(['RG', 'CNH']);
  const dia = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate() + inteiro(0, 2));
  const saida = new Date(dia.getFullYear(), dia.getMonth(), dia.getDate() + inteiro(1, 6));

  return {
    base: {
      fullName: `${nome} ${s1} ${s2}`,
      cpf: gerarCpf(sorteio),
      dateOfBirth: isoData(nascimento),
      documentType,
      documentNumber: `FICT-${String(inteiro(0, 999999)).padStart(6, '0')}`,
    },
    perfil: {
      sex,
      nationality: 'Brasileira',
      email: `${semAcento(nome).toLowerCase()}.${semAcento(s1).toLowerCase()}${inteiro(10, 99)}@example.com`,
      phone: `(${escolha(DDDS)}) 90000-${String(inteiro(0, 9999)).padStart(4, '0')}`,
      documentIssuer: `${documentType === 'RG' ? 'SSP' : 'DETRAN'}/${residencia.state}`,
      postalCode: `${inteiro(10000, 99999)}-${String(inteiro(0, 999)).padStart(3, '0')}`,
      origin,
      destination,
    },
    hospedagem: {
      unitNumber: `${inteiro(1, 5)}${doisDigitos(inteiro(1, 20))}`,
    },
    chegada: isoData(dia),
    saida: isoData(saida),
  };
}
