/*
  API falsa do MODO DEMONSTRAÇÃO (npm run demo). Só existe para mostrar o painel sem a API Java e sem banco:
  tudo fica na memória da página (some ao recarregar) e os dados abaixo são FICTÍCIOS.
  No uso normal (npm run dev / build) este arquivo nem é carregado.
*/
const uid = () => crypto.randomUUID();
const agora = (minutosAtras = 0) => new Date(Date.now() - minutosAtras * 60000).toISOString();
const dia = (n) => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10);
const erro = (status, message) => Object.assign(new Error(message), { status });

const hoteis = [
  { id: 'h1', name: 'Hotel Villa Aurora' },
  { id: 'h2', name: 'Pousada Mar Azul' },
];
const hospedes = [
  { id: 'g1', fullName: 'Marina Albuquerque Lopes', cpfMasked: '***.456.789-**', dateOfBirth: '1991-04-12', documentType: 'RG', documentNumberMasked: '***4821' },
  { id: 'g2', fullName: 'Carlos Eduardo Menezes', cpfMasked: '***.123.456-**', dateOfBirth: '1984-09-30', documentType: 'CNH', documentNumberMasked: '***9027' },
  { id: 'g3', fullName: 'Beatriz Tavares Andrade', cpfMasked: '***.987.654-**', dateOfBirth: '1998-01-22', documentType: 'RG', documentNumberMasked: '***3310' },
  { id: 'g4', fullName: 'João Pedro Siqueira', cpfMasked: '***.222.333-**', dateOfBirth: '1976-11-05', documentType: 'CNH', documentNumberMasked: '***7745' },
  { id: 'g5', fullName: 'Helena Cavalcanti Rocha', cpfMasked: '***.555.111-**', dateOfBirth: '2001-07-18', documentType: 'RG', documentNumberMasked: '***6092' },
];
const estadias = [
  { id: 's1', hotelId: 'h1', arrivalDate: dia(0), departureDate: dia(3), status: 'CONFIRMED' },
  { id: 's2', hotelId: 'h1', arrivalDate: dia(0), departureDate: dia(5), status: 'CONFIRMED' },
  { id: 's3', hotelId: 'h2', arrivalDate: dia(1), departureDate: dia(4), status: 'CONFIRMED' },
  { id: 's4', hotelId: 'h2', arrivalDate: dia(-2), departureDate: dia(1), status: 'CONFIRMED' },
];
// Dados da hospedagem que a ficha guarda: só o apartamento. Fichas do totem chegam sem ele.
const ficha = (f) => ({ reviewRequired: false, facialResult: null, facialConfirmedManually: false, pmsStatus: 'NOT_SENT', createdAt: agora(), unitNumber: null, ...f });
const fichas = [
  ficha({ id: 'f1', stayId: 's1', guestId: 'g1', status: 'PENDING', reviewRequired: true, facialResult: 'REVISAR', createdAt: agora(9), unitNumber: '305' }),
  ficha({ id: 'f2', stayId: 's2', guestId: 'g2', status: 'PENDING', reviewRequired: true, facialResult: 'DIFERENTE', createdAt: agora(14) }),
  ficha({ id: 'f3', stayId: 's3', guestId: 'g3', status: 'PENDING', facialResult: 'COMPATIVEL', createdAt: agora(25) }),
  ficha({ id: 'f4', stayId: 's4', guestId: 'g4', status: 'CONFIRMED', facialResult: 'COMPATIVEL', pmsStatus: 'SENT', createdAt: agora(60 * 30), unitNumber: '118' }),
  ficha({ id: 'f5', stayId: 's3', guestId: 'g5', status: 'PENDING', createdAt: agora(40) }),
];
// Dados pessoais completos de cada hóspede (na API de verdade ficam cifrados; as listas só trazem versões mascaradas).
const pessoais = {
  g1: { cpf: '12345678909', documentNumber: 'FICT-004821' },
  g2: { cpf: '84112345682', documentNumber: 'FICT-009027' },
  g3: { cpf: '52798765420', documentNumber: 'FICT-003310' },
  g4: { cpf: '39022233324', documentNumber: 'FICT-007745' },
  g5: { cpf: '71655511157', documentNumber: 'FICT-006092' },
};
// Perfil completo de cada hóspede (na API de verdade fica cifrado; as listas só trazem e-mail e telefone mascarados).
const lugar = (state, city) => ({ country: 'Brasil', state, city });
const perfis = {
  g1: { sex: 'F', nationality: 'Brasileira', email: 'marina.lopes@example.com', phone: '(11) 90000-4821', documentIssuer: 'SSP/SP', postalCode: '01310100', origin: lugar('SP', 'São Paulo'), destination: lugar('RJ', 'Rio de Janeiro') },
  g3: { sex: 'F', nationality: 'Brasileira', email: 'beatriz.tavares@example.com', phone: '(81) 90000-3310', documentIssuer: 'SSP/PE', postalCode: '50010000', origin: lugar('PE', 'Recife') },
  g4: { sex: 'M', nationality: 'Brasileira', email: 'joao.siqueira@example.com', phone: '(31) 90000-7745', documentIssuer: 'DETRAN/MG', postalCode: '30130000', origin: lugar('MG', 'Belo Horizonte'), destination: lugar('BA', 'Salvador') },
};
const comoLugar = (l) => ({ country: l?.country ?? null, state: l?.state ?? null, city: l?.city ?? null });
// Como na API: o CEP é guardado só com os 8 dígitos; vazio vira nulo; qualquer outra coisa é recusada.
const limparCep = (v) => {
  if (v == null || String(v).trim() === '') return null;
  const d = String(v).replace(/\D/g, '');
  if (d.length !== 8) throw erro(400, 'O CEP deve ter 8 dígitos.');
  return d;
};
const perfilCompleto = (p = {}) => ({
  sex: p.sex ?? null, nationality: p.nationality ?? null, email: p.email ?? null, phone: p.phone ?? null, documentIssuer: p.documentIssuer ?? null,
  postalCode: limparCep(p.postalCode), origin: comoLugar(p.origin), destination: comoLugar(p.destination),
});
const mascaraEmail = (e) => (e ? (e.indexOf('@') < 1 ? '***' : `${e[0]}***${e.slice(e.indexOf('@'))}`) : null);
const mascaraTelefone = (t) => (t ? '*'.repeat(Math.max(0, t.length - 4)) + t.slice(-4) : null);
const mascaraCep = (c) => (c ? `*****-${c.slice(5)}` : null);
const comPerfil = (g) => {
  const { email, phone, postalCode, ...resto } = perfilCompleto(perfis[g.id]);
  return { ...g, profile: { ...resto, emailMasked: mascaraEmail(email), phoneMasked: mascaraTelefone(phone), postalCodeMasked: mascaraCep(postalCode) } };
};
// As mesmas regras da API: o demo também recusa o que ela recusaria.
const validarPerfil = (p = {}) => {
  if (p.sex && !['M', 'F', 'O'].includes(p.sex)) throw erro(400, 'Corpo da requisição ausente ou inválido.');
  if (p.email && !/^[^\s@]+@[^\s@]+$/.test(p.email)) throw erro(400, 'Dados da requisição inválidos. email: o e-mail é inválido');
  if (p.phone && !/^[0-9+()\-\s]{8,20}$/.test(p.phone)) throw erro(400, 'Dados da requisição inválidos. phone: o telefone deve ter de 8 a 20 caracteres');
  if (p.postalCode && !/^\d{5}-?\d{3}$/.test(p.postalCode)) throw erro(400, 'Dados da requisição inválidos. postalCode: o CEP deve ter 8 dígitos, como 13000-000');
};
const validarDetalhes = (d = {}) => {
  if (d.unitNumber != null && String(d.unitNumber).length > 20) throw erro(400, 'Dados da requisição inválidos. unitNumber: o apartamento deve ter no máximo 20 caracteres');
};
const detalhesDe = (d = {}) => ({ unitNumber: d.unitNumber == null || String(d.unitNumber).trim() === '' ? null : String(d.unitNumber).trim() });

const usuarios = [
  { id: 'u1', username: 'admin', role: 'ADMIN', active: true, createdAt: agora(60 * 24 * 30) },
  { id: 'u2', username: 'recepcao', role: 'RECEPCIONISTA', active: true, createdAt: agora(60 * 24 * 20) },
  { id: 'u3', username: 'totem-saguao', role: 'TOTEM', active: true, createdAt: agora(60 * 24 * 10) },
  { id: 'u4', username: 'estagio', role: 'RECEPCIONISTA', active: false, createdAt: agora(60 * 24 * 40) },
];
const auditoria = [
  ['admin', 'LOGIN', 'USER', 'u1', 2], ['recepcao', 'READ', 'GUEST', 'g1', 6], ['totem-saguao', 'CREATE', 'FNRH', 'f1', 9],
  ['totem-saguao', 'CREATE', 'FNRH', 'f2', 14], ['recepcao', 'UPDATE', 'FNRH', 'f4', 35], ['admin', 'READ', 'GUEST', 'g3', 50],
  ['recepcao', 'READ', 'GUEST', 'g4', 90], ['admin', 'CREATE', 'HOTEL', 'h2', 600],
].map(([username, action, resourceType, resourceId, min]) => ({ username, action, resourceType, resourceId, occurredAt: agora(min) }));

// Uns 20 segundos depois do primeiro uso, "chega" um check-in do totem: mostra a atualização automática do painel.
let chegou = false;
function agendarCheckinDoTotem() {
  if (chegou) return;
  chegou = true;
  setTimeout(() => {
    hospedes.push({ id: 'g6', fullName: 'Camila Ferraz Duarte', cpfMasked: '***.321.654-**', dateOfBirth: '1995-03-09', documentType: 'RG', documentNumberMasked: '***5518' });
    pessoais.g6 = { cpf: '24832165445', documentNumber: 'FICT-005518' };
    estadias.push({ id: 's5', hotelId: 'h1', arrivalDate: dia(0), departureDate: dia(2), status: 'CONFIRMED' });
    // Como o totem de verdade: o check-in já deixa a ficha salva (pendente), só com os dados do documento.
    fichas.push(ficha({ id: 'f6', stayId: 's5', guestId: 'g6', status: 'PENDING', reviewRequired: true, facialResult: 'REVISAR' }));
  }, 20000);
}

const registrar = (username, action, resourceType, resourceId) => auditoria.unshift({ username, action, resourceType, resourceId, occurredAt: agora() });
const achar = (lista, id) => lista.find((x) => x.id === id) ?? (() => { throw erro(404, 'Não encontrado.'); })();
const remover = (lista, id) => { const i = lista.findIndex((x) => x.id === id); if (i < 0) throw erro(404, 'Não encontrado.'); lista.splice(i, 1); };

export async function demoApi(path, { method = 'GET', body } = {}) {
  await new Promise((r) => setTimeout(r, 120)); // um pouquinho de espera, como numa API de verdade
  const p = path.split('?')[0];
  const m = (re) => p.match(re);
  const copia = (x) => JSON.parse(JSON.stringify(x));
  let r;

  if (method === 'POST' && p === '/auth/login') {
    agendarCheckinDoTotem();
    return { accessToken: 'demo', tokenType: 'Bearer', expiresInSeconds: 3600, role: body.username === 'admin' ? 'ADMIN' : 'RECEPCIONISTA' };
  }
  if (method === 'GET') {
    if (p === '/guests') return copia(hospedes.map(comPerfil));
    if (p === '/stays') return copia(estadias);
    if (p === '/fnrh-registrations') return copia(fichas);
    if (p === '/hotels') return copia(hoteis);
    if (p === '/users') return copia(usuarios);
    if (p === '/audit') return copia(auditoria.slice(0, 100));
  }
  if (method === 'GET' && (r = m(/^\/guests\/([^/]+)\/profile$/))) {
    achar(hospedes, r[1]); registrar('demo', 'READ', 'GUEST', r[1]);
    return copia(perfilCompleto(perfis[r[1]]));
  }
  if (method === 'GET' && (r = m(/^\/fnrh-registrations\/([^/]+)\/ficha$/))) {
    // Folha para imprimir: dados pessoais sem máscara. Na API de verdade isto é auditado (leitura da FNRH e do hóspede).
    const f = achar(fichas, r[1]); const g = achar(hospedes, f.guestId); const e = achar(estadias, f.stayId);
    registrar('demo', 'READ', 'GUEST', g.id); registrar('demo', 'READ', 'FNRH', f.id);
    return copia({
      id: f.id, status: f.status, pmsStatus: f.pmsStatus, createdAt: f.createdAt,
      hotelName: hoteis.find((h) => h.id === e.hotelId)?.name ?? '', arrivalDate: e.arrivalDate, departureDate: e.departureDate, unitNumber: f.unitNumber,
      fullName: g.fullName, cpf: pessoais[g.id]?.cpf ?? null, dateOfBirth: g.dateOfBirth, documentType: g.documentType, documentNumber: pessoais[g.id]?.documentNumber ?? null,
      profile: perfilCompleto(perfis[g.id]),
    });
  }
  if (method === 'PUT' && (r = m(/^\/guests\/([^/]+)\/profile$/))) {
    const g = achar(hospedes, r[1]); validarPerfil(body);
    perfis[g.id] = perfilCompleto(body); registrar('demo', 'UPDATE', 'GUEST', g.id);
    return copia(comPerfil(g));
  }
  if (method === 'PUT' && (r = m(/^\/fnrh-registrations\/([^/]+)\/details$/))) {
    const f = achar(fichas, r[1]);
    if (f.pmsStatus === 'SENT') throw erro(409, 'Esta FNRH já foi enviada ao PMS e não pode mais ser alterada.');
    validarDetalhes(body); Object.assign(f, detalhesDe(body)); registrar('demo', 'UPDATE', 'FNRH', f.id);
    return copia(f);
  }
  if (method === 'POST' && p === '/guests') {
    if (!body.consentAccepted) throw erro(400, 'O consentimento do hóspede é obrigatório.');
    if (String(body.cpf).length !== 11) throw erro(400, 'O CPF deve ter 11 dígitos.');
    validarPerfil(body.profile);
    const g = { id: uid(), fullName: body.fullName, cpfMasked: `***.${body.cpf.slice(3, 6)}.${body.cpf.slice(6, 9)}-**`, dateOfBirth: body.dateOfBirth, documentType: body.documentType, documentNumberMasked: `***${String(body.documentNumber).slice(-3)}` };
    hospedes.push(g); pessoais[g.id] = { cpf: body.cpf, documentNumber: body.documentNumber }; perfis[g.id] = perfilCompleto(body.profile); registrar('demo', 'CREATE', 'GUEST', g.id); return copia(comPerfil(g));
  }
  if (method === 'DELETE' && (r = m(/^\/guests\/(.+)$/))) { remover(hospedes, r[1]); registrar('demo', 'DELETE', 'GUEST', r[1]); return null; }
  if (method === 'POST' && p === '/stays') {
    if (body.departureDate < body.arrivalDate) throw erro(400, 'A saída não pode ser antes da chegada.');
    const s = { id: uid(), hotelId: body.hotelId, arrivalDate: body.arrivalDate, departureDate: body.departureDate, status: 'CONFIRMED' };
    estadias.push(s); return copia(s);
  }
  if (method === 'DELETE' && (r = m(/^\/stays\/(.+)$/))) { remover(estadias, r[1]); return null; }
  if (method === 'POST' && p === '/fnrh-registrations') {
    validarDetalhes(body.details);
    const f = ficha({ id: uid(), stayId: body.stayId, guestId: body.guestId, status: 'PENDING', ...detalhesDe(body.details) });
    fichas.push(f); return copia(f);
  }
  if (method === 'POST' && (r = m(/^\/fnrh-registrations\/([^/]+)\/confirm$/))) { achar(fichas, r[1]).status = 'CONFIRMED'; registrar('demo', 'UPDATE', 'FNRH', r[1]); return null; }
  if (method === 'POST' && (r = m(/^\/fnrh-registrations\/([^/]+)\/face-check\/confirm$/))) { achar(fichas, r[1]).facialConfirmedManually = true; registrar('demo', 'UPDATE', 'FNRH', r[1]); return null; }
  if (method === 'PUT' && (r = m(/^\/fnrh-registrations\/([^/]+)$/))) { Object.assign(achar(fichas, r[1]), body); return null; }
  if (method === 'DELETE' && (r = m(/^\/fnrh-registrations\/(.+)$/))) { remover(fichas, r[1]); return null; }
  if (method === 'POST' && p === '/hotels') { const h = { id: uid(), name: body.name }; hoteis.push(h); return copia(h); }
  if (method === 'DELETE' && (r = m(/^\/hotels\/(.+)$/))) { remover(hoteis, r[1]); return null; }
  if (method === 'POST' && p === '/users') {
    if (usuarios.some((u) => u.username === body.username)) throw erro(409, 'Já existe um usuário com esse nome.');
    const u = { id: uid(), username: body.username, role: body.role, active: true, createdAt: agora() };
    usuarios.push(u); return copia(u);
  }
  if (method === 'DELETE' && (r = m(/^\/users\/(.+)$/))) { achar(usuarios, r[1]).active = false; return null; }
  if (method === 'POST' && p === '/privacy/retention/run') return { anonymizedGuests: 0, retentionDays: 365 };

  throw erro(404, `Rota não existe no modo demonstração: ${method} ${p}`);
}
