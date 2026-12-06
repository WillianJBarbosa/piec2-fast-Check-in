// Teste da lógica da ficha FNRH completa (src/fnrh.js), da folha de impressão e da API falsa do modo demonstração.
// Rode com: npm test. Não precisa de navegador, da API nem de banco. Só dados inventados.
import assert from 'node:assert/strict';
import { webcrypto } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import {
  SEXOS, SEXO_NOME, REGEX_TELEFONE, REGEX_EMAIL, REGEX_CEP,
  baseParaApi, cepFormatado, cpfFormatado, cpfValido, dadosDaFolha, dataBr, detalhesParaApi, erroHospedagem, erroPerfil,
  faltando, gerarCpf, gerarFicticia, hospedagemDeFicha, hospedagemVazia, isoData, lugarTexto, perfilDeApi, perfilParaApi, perfilVazio,
} from './src/fnrh.js';

globalThis.crypto ??= webcrypto; // o demo usa crypto.randomUUID; no Node 18 o global ainda não existe

let n = 0;
const caso = async (nome, fn) => { await fn(); n += 1; console.log(`ok   ${nome}`); };

// gerador de números repetível (mulberry32), para o teste dar sempre o mesmo resultado
const semente = (s) => () => {
  s |= 0; s = (s + 0x6d2b79f5) | 0;
  let t = Math.imul(s ^ (s >>> 15), 1 | s);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const HOJE = new Date(2026, 11, 6); // 06/12/2026

await caso('cpfValido: aceita CPF de dígitos certos e recusa os errados', () => {
  assert.equal(cpfValido('11144477735'), true);
  assert.equal(cpfValido('111.444.777-35'), true);
  assert.equal(cpfValido('11144477734'), false);
  assert.equal(cpfValido('11111111111'), false);
  assert.equal(cpfValido('123'), false);
  assert.equal(cpfValido(''), false);
});

await caso('gerarCpf: 300 CPFs, todos com dígitos verificadores corretos e sem repetidos', () => {
  const sorteio = semente(7);
  const vistos = new Set();
  for (let i = 0; i < 300; i += 1) {
    const cpf = gerarCpf(sorteio);
    assert.match(cpf, /^\d{11}$/);
    assert.equal(cpfValido(cpf), true, cpf);
    vistos.add(cpf);
  }
  assert.ok(vistos.size > 290, 'muitos CPFs repetidos');
});

await caso('gerarFicticia: ficha completa, coerente e dentro das regras da API', () => {
  const sexos = new Set();
  for (let semente_ = 1; semente_ <= 60; semente_ += 1) {
    const f = gerarFicticia(semente(semente_), HOJE);
    const { base, perfil, hospedagem } = f;

    assert.ok(base.fullName.trim().split(/\s+/).length >= 3, 'nome com nome e dois sobrenomes');
    assert.equal(cpfValido(base.cpf), true);
    assert.ok(['RG', 'CNH'].includes(base.documentType));
    assert.match(base.documentNumber, /^FICT-\d{6}$/);
    assert.ok(base.documentNumber.length <= 30);

    // maior de idade na data de hoje
    const nasc = new Date(`${base.dateOfBirth}T00:00:00`);
    let idade = HOJE.getFullYear() - nasc.getFullYear();
    if (HOJE < new Date(HOJE.getFullYear(), nasc.getMonth(), nasc.getDate())) idade -= 1;
    assert.ok(idade >= 18 && idade <= 70, `idade ${idade}`);

    assert.ok(SEXOS.some(([v]) => v === perfil.sex));
    sexos.add(perfil.sex);
    assert.equal(perfil.nationality, 'Brasileira');
    assert.match(perfil.email, REGEX_EMAIL);
    assert.match(perfil.email, /^[a-z0-9.]+@example\.com$/, 'e-mail sem acento e em domínio reservado');
    assert.match(perfil.phone, REGEX_TELEFONE);
    assert.ok(perfil.documentIssuer.length <= 30);
    assert.match(perfil.postalCode, /^\d{5}-\d{3}$/);
    assert.match(perfil.postalCode, REGEX_CEP);
    assert.deepEqual(Object.keys(perfil).sort(), ['destination', 'documentIssuer', 'email', 'nationality', 'origin', 'phone', 'postalCode', 'sex'], 'sem profissão nem residência por cidade');
    for (const l of [perfil.origin, perfil.destination]) {
      assert.equal(l.country, 'Brasil');
      assert.match(l.state, /^[A-Z]{2}$/);
      assert.ok(l.city.length > 0 && l.city.length <= 80);
    }
    assert.notEqual(perfil.origin.city, perfil.destination.city, 'procedência e destino diferentes');

    assert.deepEqual(Object.keys(hospedagem), ['unitNumber'], 'da hospedagem só o apartamento');
    assert.match(hospedagem.unitNumber, /^\d{3}$/);

    assert.ok(f.chegada >= isoData(HOJE), 'chegada não é no passado');
    assert.ok(f.saida > f.chegada, 'saída depois da chegada');

    // o que sai do gerador passa nas conferências do formulário e não deixa nada faltando
    assert.equal(erroPerfil(perfil), '');
    assert.equal(erroHospedagem(hospedagem), '');
    const api = perfilParaApi(perfil);
    const hospede = { profile: { ...api, postalCodeMasked: '*****-000' } };
    assert.deepEqual(faltando(hospede, detalhesParaApi(hospedagem)), []);
  }
  assert.deepEqual([...sexos].sort(), ['F', 'M', 'O'], 'o gerador também sorteia "Outro"');
});

await caso('gerarFicticia: mesma semente dá a mesma ficha; sementes diferentes dão fichas diferentes', () => {
  assert.deepEqual(gerarFicticia(semente(42), HOJE), gerarFicticia(semente(42), HOJE));
  assert.notDeepEqual(gerarFicticia(semente(42), HOJE), gerarFicticia(semente(43), HOJE));
});

await caso('SEXOS: Feminino, Masculino e Outro', () => {
  assert.deepEqual(SEXOS, [['F', 'Feminino'], ['M', 'Masculino'], ['O', 'Outro']]);
  assert.equal(SEXO_NOME.O, 'Outro');
});

await caso('perfilParaApi: manda só o preenchido, sem espaços nas pontas e sem lugar vazio', () => {
  const p = perfilVazio();
  assert.deepEqual(perfilParaApi(p), {});
  p.sex = 'O';
  p.nationality = '  Brasileira ';
  p.postalCode = ' 13000-000 ';
  p.origin.city = ' Recife ';
  p.destination.country = '   ';
  assert.deepEqual(perfilParaApi(p), { sex: 'O', nationality: 'Brasileira', postalCode: '13000-000', origin: { city: 'Recife' } });
  assert.equal('sex' in perfilParaApi(perfilVazio()), false, 'sexo vazio não vai (a API recusa texto vazio no enum)');
  assert.equal('postalCode' in perfilParaApi(perfilVazio()), false, 'CEP vazio não vai');
});

await caso('perfilParaApi e perfilDeApi: ida e volta mantêm tudo; o CEP volta formatado', () => {
  const { perfil } = gerarFicticia(semente(9), HOJE);
  assert.deepEqual(perfilDeApi(perfilParaApi(perfil)), perfil);
  assert.deepEqual(perfilDeApi(null), perfilVazio());
  assert.deepEqual(perfilDeApi({ sex: null, postalCode: null, origin: { country: null } }), perfilVazio());
  assert.equal(perfilDeApi({ postalCode: '13000000' }).postalCode, '13000-000', 'a API guarda só os 8 dígitos');
  // perfil gravado antes desta versão (com profissão e residência) abre sem erro e sem esses campos
  const antigo = perfilDeApi({ sex: 'F', occupation: 'Arquiteta', residence: { city: 'Recife' } });
  assert.equal(antigo.sex, 'F');
  assert.equal('occupation' in antigo, false);
  assert.equal('residence' in antigo, false);
});

await caso('detalhesParaApi: só o apartamento, sem espaços nas pontas, e ignora o vazio', () => {
  assert.deepEqual(detalhesParaApi(hospedagemVazia()), {});
  assert.deepEqual(detalhesParaApi({ unitNumber: ' 101 ' }), { unitNumber: '101' });
  assert.deepEqual(detalhesParaApi({ unitNumber: '   ' }), {});
  assert.deepEqual(detalhesParaApi({ travelReason: 'NEGOCIOS', guestsCount: '2', unitNumber: '7' }), { unitNumber: '7' }, 'campos antigos não vão mais');
  assert.deepEqual(hospedagemDeFicha(null), hospedagemVazia());
  assert.deepEqual(hospedagemDeFicha({ unitNumber: '305', travelReason: 'X' }), { unitNumber: '305' });
});

await caso('baseParaApi: CPF só com dígitos e textos sem espaços nas pontas', () => {
  const b = baseParaApi({ fullName: ' Ana Teste ', cpf: '111.444.777-35', dateOfBirth: '1990-01-02', documentType: 'RG', documentNumber: ' X1 ' });
  assert.deepEqual(b, { fullName: 'Ana Teste', cpf: '11144477735', dateOfBirth: '1990-01-02', documentType: 'RG', documentNumber: 'X1' });
});

await caso('erroPerfil e erroHospedagem: mesmas regras da API', () => {
  assert.equal(erroPerfil({ email: 'ana@example.com', phone: '(11) 90000-1234', postalCode: '13000-000' }), '');
  assert.equal(erroPerfil({}), '');
  assert.match(erroPerfil({ email: 'isso-nao-e-email' }), /e-mail/);
  assert.match(erroPerfil({ phone: 'abc' }), /telefone/);
  assert.match(erroPerfil({ phone: '123' }), /telefone/);
  for (const bom of ['13000-000', '13000000', ' 13000-000 ', '']) assert.equal(erroPerfil({ postalCode: bom }), '', bom);
  for (const ruim of ['1300-000', '130000000', 'abcde-fgh', '13000-00', '13 000-000']) assert.match(erroPerfil({ postalCode: ruim }), /CEP/, ruim);
  assert.equal(erroHospedagem({ unitNumber: '' }), '');
  assert.equal(erroHospedagem({ unitNumber: 'x'.repeat(20) }), '');
  assert.match(erroHospedagem({ unitNumber: 'x'.repeat(21) }), /20 caracteres/);
});

await caso('faltando: lista o que a ficha ainda não tem', () => {
  const tudo = ['sexo', 'nacionalidade', 'CEP', 'procedência', 'destino', 'apartamento'];
  assert.deepEqual(faltando(undefined, undefined), tudo);
  assert.deepEqual(faltando({ id: 'g' }, { id: 'f' }), tudo, 'check-in do totem: só o básico');
  const hospede = {
    profile: {
      sex: 'O', nationality: 'Brasileira', postalCodeMasked: '*****-000',
      origin: { country: 'Brasil', state: 'RJ', city: 'Rio de Janeiro' },
      destination: { country: 'Brasil', city: null },
    },
  };
  assert.deepEqual(faltando(hospede, { unitNumber: '101' }), ['destino']);
  hospede.profile.destination.city = 'Recife';
  assert.deepEqual(faltando(hospede, { unitNumber: '101' }), []);
  assert.deepEqual(faltando(hospede, { unitNumber: null }), ['apartamento']);
  hospede.profile.postalCodeMasked = null;
  assert.deepEqual(faltando(hospede, { unitNumber: '101' }), ['CEP']);
});

await caso('formatação: CEP, CPF, data e lugar', () => {
  assert.equal(cepFormatado('13000000'), '13000-000');
  assert.equal(cepFormatado('13000-000'), '13000-000');
  assert.equal(cepFormatado('1300'), '1300');
  assert.equal(cepFormatado(null), '');
  assert.equal(cpfFormatado('12345678909'), '123.456.789-09');
  assert.equal(cpfFormatado('123.456.789-09'), '123.456.789-09');
  assert.equal(cpfFormatado('123'), '123');
  assert.equal(cpfFormatado(undefined), '');
  assert.equal(dataBr('2026-12-06'), '06/12/2026');
  assert.equal(dataBr('2026-12-06T10:00:00Z'), '06/12/2026');
  assert.equal(dataBr(null), '');
  assert.equal(dataBr('lixo'), '');
  assert.equal(lugarTexto({ city: 'Recife', state: 'PE', country: 'Brasil' }), 'Recife / PE / Brasil');
  assert.equal(lugarTexto({ city: 'Recife', state: null, country: ' ' }), 'Recife');
  assert.equal(lugarTexto(null), '');
});

await caso('dadosDaFolha: ficha completa vira texto pronto para a folha', () => {
  const emitida = new Date(2026, 11, 6, 15, 30);
  const d = dadosDaFolha({
    id: 'abcdef12-0000-4000-8000-000000000000', status: 'CONFIRMED', pmsStatus: 'SENT', createdAt: '2026-12-06T18:00:00Z',
    hotelName: 'Hotel Villa Aurora', arrivalDate: '2026-12-07', departureDate: '2026-12-10', unitNumber: ' 305 ',
    fullName: 'Marina Albuquerque Lopes', cpf: '12345678909', dateOfBirth: '1991-04-12', documentType: 'RG', documentNumber: 'FICT-004821',
    profile: {
      sex: 'F', nationality: 'Brasileira', email: 'marina.lopes@example.com', phone: '(11) 90000-4821', documentIssuer: 'SSP/SP', postalCode: '01310100',
      origin: { country: 'Brasil', state: 'SP', city: 'São Paulo' }, destination: { country: 'Brasil', state: 'RJ', city: 'Rio de Janeiro' },
    },
  }, emitida);
  assert.deepEqual(d, {
    protocolo: 'ABCDEF12', emitidaEm: emitida.toLocaleString('pt-BR'),
    hotel: 'Hotel Villa Aurora', chegada: '07/12/2026', saida: '10/12/2026', apartamento: '305',
    nome: 'Marina Albuquerque Lopes', cpf: '123.456.789-09', nascimento: '12/04/1991', sexo: 'F', nacionalidade: 'Brasileira',
    tipoDocumento: 'RG', numeroDocumento: 'FICT-004821', orgaoExpedidor: 'SSP/SP',
    email: 'marina.lopes@example.com', telefone: '(11) 90000-4821', cep: '01310-100',
    procedencia: 'São Paulo / SP / Brasil', destino: 'Rio de Janeiro / RJ / Brasil',
    situacao: 'Confirmada', pms: 'Enviada ao PMS',
  });
});

await caso('dadosDaFolha: ficha do totem (só o básico) deixa o resto em branco, sem quebrar', () => {
  const d = dadosDaFolha({
    id: '12345678-0000-4000-8000-000000000000', status: 'PENDING', pmsStatus: 'NOT_SENT', hotelName: 'Pousada Mar Azul',
    arrivalDate: '2026-12-07', departureDate: '2026-12-09', unitNumber: null,
    fullName: 'Carlos Eduardo Menezes', cpf: '84112345682', dateOfBirth: '1984-09-30', documentType: 'CNH', documentNumber: 'FICT-009027',
    profile: { sex: null, nationality: null, email: null, phone: null, documentIssuer: null, postalCode: null, origin: { country: null, state: null, city: null }, destination: {} },
  });
  for (const k of ['apartamento', 'sexo', 'nacionalidade', 'orgaoExpedidor', 'email', 'telefone', 'cep', 'procedencia', 'destino']) assert.equal(d[k], '', k);
  assert.equal(d.nome, 'Carlos Eduardo Menezes');
  assert.equal(d.cpf, '841.123.456-82');
  assert.equal(d.situacao, 'Pendente de confirmação');
  assert.equal(d.pms, 'Não enviada ao PMS');
  // resposta quase vazia também não quebra
  const vazio = dadosDaFolha({});
  assert.equal(vazio.nome, '');
  assert.equal(vazio.protocolo, '');
  assert.equal(vazio.sexo, '');
});

await caso('API falsa (modo demonstração): ficha sem máscara, CEP e sexo "Outro" validados, apartamento limpo', async () => {
  const { demoApi } = await import('./src/demo.js');
  const falha = async (fn) => { try { await fn(); } catch (e) { return e; } return null; };

  // a ficha impressa traz os dados pessoais completos
  const f1 = await demoApi('/fnrh-registrations/f1/ficha');
  assert.equal(f1.cpf, '12345678909');
  assert.equal(f1.documentNumber, 'FICT-004821');
  assert.equal(f1.unitNumber, '305');
  assert.equal(f1.profile.postalCode, '01310100');
  assert.ok(f1.hotelName && f1.arrivalDate && f1.departureDate);
  assert.equal((await falha(() => demoApi('/fnrh-registrations/nao-existe/ficha'))).status, 404);

  // a lista traz o CEP mascarado e nunca o completo
  const g1 = (await demoApi('/guests')).find((g) => g.id === 'g1');
  assert.equal(g1.profile.postalCodeMasked, '*****-100');
  assert.equal('postalCode' in g1.profile, false);
  assert.equal('occupation' in g1.profile, false);

  // CEP e sexo: mesmas regras da API
  assert.equal((await falha(() => demoApi('/guests/g2/profile', { method: 'PUT', body: { postalCode: '1300-000' } }))).status, 400);
  assert.equal((await falha(() => demoApi('/guests/g2/profile', { method: 'PUT', body: { sex: 'X' } }))).status, 400);
  await demoApi('/guests/g2/profile', { method: 'PUT', body: { sex: 'O', postalCode: '13000-000' } });
  const p2 = await demoApi('/guests/g2/profile');
  assert.equal(p2.sex, 'O');
  assert.equal(p2.postalCode, '13000000', 'guarda só os 8 dígitos');

  // apartamento: limpa com corpo vazio, recusa mais de 20 caracteres, recusa depois do envio ao PMS
  assert.equal((await demoApi('/fnrh-registrations/f2/details', { method: 'PUT', body: { unitNumber: ' 205 ' } })).unitNumber, '205');
  assert.equal((await demoApi('/fnrh-registrations/f2/details', { method: 'PUT', body: {} })).unitNumber, null);
  assert.equal((await falha(() => demoApi('/fnrh-registrations/f2/details', { method: 'PUT', body: { unitNumber: 'x'.repeat(21) } }))).status, 400);
  assert.equal((await falha(() => demoApi('/fnrh-registrations/f4/details', { method: 'PUT', body: { unitNumber: '999' } }))).status, 409);
  assert.equal((await demoApi('/fnrh-registrations/f4/ficha')).unitNumber, '118');

  // ficha criada pelo painel já nasce salva e imprimível, com o CPF completo que foi digitado
  const cpf = gerarCpf(semente(3));
  const g = await demoApi('/guests', { method: 'POST', body: { fullName: 'Teste Fictício Silva', cpf, dateOfBirth: '1990-01-02', documentType: 'RG', documentNumber: 'FICT-000001', consentAccepted: true, profile: { sex: 'O', postalCode: '13000-000' } } });
  const f = await demoApi('/fnrh-registrations', { method: 'POST', body: { stayId: 's1', guestId: g.id, details: { unitNumber: '42' } } });
  const nova = await demoApi(`/fnrh-registrations/${f.id}/ficha`);
  assert.equal(nova.cpf, cpf);
  assert.equal(nova.documentNumber, 'FICT-000001');
  assert.equal(nova.unitNumber, '42');
  assert.equal(nova.profile.sex, 'O');
  assert.equal(nova.status, 'PENDING');
});

await caso('lista de sexos bate com o enum Sex da API Java (M, F e O)', () => {
  const dir = new URL('../src/main/java/br/com/fastcheckin/domain/', import.meta.url);
  const url = new URL('guest/Sex.java', dir);
  if (!existsSync(url)) {
    console.log('     (arquivo .java não encontrado ao lado do painel: conferência pulada)');
    return;
  }
  const sexo = readFileSync(url, 'utf8');
  const valores = [...sexo.matchAll(/^\s*([A-Z]),?$/gm)].map((m) => m[1]);
  assert.deepEqual(valores.sort(), ['F', 'M', 'O']);
  assert.deepEqual(SEXOS.map(([v]) => v).sort(), valores);
});

console.log(`\n${n} grupos de testes passaram.`);
