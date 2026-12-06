import { useEffect, useState } from 'react';
import { api, data as dt } from './api';
import * as I from './icons.jsx';
import { Botao, Erro, Estado, ROSTO, Rosto, Rotulo, Selo, Tabela, Titulo, cartao, campo, situacao, useAcao } from './ui.jsx';
import FichaCompleta from './FichaCompleta.jsx';
import FichaImpressao, { Impressora } from './FichaImpressao.jsx';
import { faltando } from './fnrh.js';

/* ---------- regras de confirmação (a lógica é a mesma de antes; só o visual mudou) ---------- */
const confirmar = (f, rodar) => {
  if (f.reviewRequired && !confirm('Você conferiu os dados com o documento do hóspede?')) return;
  const rostoPendente = (f.facialResult === 'REVISAR' || f.facialResult === 'DIFERENTE') && !f.facialConfirmedManually;
  if (rostoPendente && !confirm('O rosto está como "' + ROSTO[f.facialResult][0] + '" e ainda não foi conferido por você. Confirmar a ficha mesmo assim?')) return;
  rodar(() => api(`/fnrh-registrations/${f.id}/confirm`, { method: 'POST' }));
};
const confirmarRosto = (f, rodar) => {
  if (!confirm('Você conferiu pessoalmente que o hóspede é a pessoa do documento?')) return;
  rodar(() => api(`/fnrh-registrations/${f.id}/face-check/confirm`, { method: 'POST' }));
};
const nomeEstadia = (s, hoteis) => `${hoteis.find((h) => h.id === s.hotelId)?.name ?? 'Hotel'} · ${dt(s.arrivalDate)} a ${dt(s.departureDate)}`;

/* ---------- telas ---------- */
function Resumo({ icone: Icone, rotulo, n, destaque, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`group flex items-center gap-4 rounded-2xl p-5 text-left shadow-cartao ring-1 transition hover:-translate-y-0.5 hover:shadow-lg focus:outline-none focus-visible:ring-4 focus-visible:ring-ouro/40 ${
        destaque ? 'bg-red-50 ring-red-200' : 'bg-white ring-ardosia/10'
      }`}
    >
      <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl ${destaque ? 'bg-red-600 text-white' : 'bg-ardosia text-ouro-claro'}`}>
        <Icone className="h-6 w-6" />
      </span>
      <span>
        <span className={`block font-titulo text-3xl font-extrabold leading-none ${destaque ? 'text-red-800' : 'text-ardosia-escuro'}`}>{n}</span>
        <span className="mt-1 block text-sm text-ardosia/80">{rotulo}</span>
      </span>
    </button>
  );
}

export function Inicio({ dados, recarregar, ir, usuario }) {
  const { erro, ocupado, rodar } = useAcao(recarregar);
  const pend = dados.fnrh.filter((f) => f.status === 'PENDING').sort((a, b) => Number(b.reviewRequired) - Number(a.reviewRequired));
  const rev = pend.filter((f) => f.reviewRequired).length;
  const nomeH = (id) => dados.guests.find((g) => g.id === id)?.fullName ?? 'Hóspede';
  return (
    <>
      <section className="relative mb-6 overflow-hidden rounded-2xl shadow-cartao">
        <img src="/img/hotel-noite.jpg" alt="Fachada do hotel ao anoitecer" className="h-48 w-full object-cover md:h-60" />
        <div className="absolute inset-0 flex flex-col justify-end bg-gradient-to-t from-ardosia-escuro/95 via-ardosia-escuro/45 to-transparent p-6 text-white">
          <p className="text-sm text-ouro-claro">Olá, {usuario}</p>
          <h1 className="font-titulo text-3xl font-extrabold">Painel da recepção</h1>
        </div>
      </section>

      <section aria-label="Resumo" className="mb-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Resumo icone={I.Pessoas} rotulo="Hóspedes" n={dados.guests.length} onClick={() => ir('hospedes')} />
        <Resumo icone={I.Calendario} rotulo="Estadias" n={dados.stays.length} onClick={() => ir('estadias')} />
        <Resumo icone={I.FichaCheck} rotulo="Fichas pendentes" n={pend.length} onClick={() => ir('fichas')} />
        <Resumo icone={I.Alerta} rotulo="Para revisar" n={rev} destaque={rev > 0} onClick={() => ir('fichas')} />
      </section>

      <h2 className="font-titulo text-lg font-extrabold text-ardosia-escuro">Fichas para conferir</h2>
      <p className="mb-3 mt-1 text-sm text-ardosia/80">Check-ins feitos no totem. As marcadas como “Revisar” vêm primeiro: confira com o documento do hóspede antes de confirmar.</p>
      <Erro m={erro} />
      <Tabela cols={['Hóspede', 'Estadia', 'Situação', 'Ação']} vazio="Nenhuma ficha pendente. A lista se atualiza sozinha a cada 10 segundos."
        linhas={pend.slice(0, 8).map((f) => [<span key="n" className="font-medium text-ardosia-escuro">{nomeH(f.guestId)}</span>, nomeEstadia(dados.stays.find((s) => s.id === f.stayId) ?? {}, dados.hotels), situacao(f),
          <Botao key="c" cor="ouro" disabled={ocupado} onClick={() => confirmar(f, rodar)}><I.Check className="h-4 w-4" />Confirmar ficha</Botao>])} />
      {pend.length > 8 && <button onClick={() => ir('fichas')} className="mt-3 text-sm font-semibold text-ardosia underline underline-offset-4">Ver todas as fichas</button>}
    </>
  );
}

export function Hospedes({ dados, recarregar }) {
  const { erro, ocupado, rodar } = useAcao(recarregar);
  const vazio = { fullName: '', cpf: '', dateOfBirth: '', documentType: 'RG', documentNumber: '', consent: false };
  const [f, setF] = useState(vazio);
  const [aberto, setAberto] = useState(false);
  const [busca, setBusca] = useState('');
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value });
  const filtrados = dados.guests.filter((g) => g.fullName.toLowerCase().includes(busca.toLowerCase()));

  const salvar = async (e) => {
    e.preventDefault();
    const ok = await rodar(() => api('/guests', { method: 'POST', body: { ...f, cpf: f.cpf.replace(/\D/g, ''), consentAccepted: f.consent } }));
    if (ok) { setF(vazio); setAberto(false); }
  };
  return (
    <>
      <Titulo icone={I.Pessoas} t="Hóspedes" sub="CPF e documento aparecem mascarados. Os dados completos ficam cifrados no banco." />
      <div className="mb-4 flex flex-wrap gap-3">
        <div className="relative min-w-0 flex-1">
          <I.Busca className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ardosia/60" />
          <input aria-label="Buscar hóspede" placeholder="Buscar pelo nome" value={busca} onChange={(e) => setBusca(e.target.value)} className={`${campo} pl-9`} />
        </div>
        <Botao onClick={() => setAberto(!aberto)}>{aberto ? <><I.Fechar className="h-4 w-4" />Fechar</> : <><I.Mais className="h-4 w-4" />Novo hóspede</>}</Botao>
      </div>
      {aberto && (
        <form onSubmit={salvar} className={`mb-6 grid gap-4 md:grid-cols-2 ${cartao}`}>
          <Rotulo t="Nome completo"><input required value={f.fullName} onChange={set('fullName')} className={campo} /></Rotulo>
          <Rotulo t="CPF (11 dígitos)"><input required inputMode="numeric" value={f.cpf} onChange={set('cpf')} className={campo} /></Rotulo>
          <Rotulo t="Data de nascimento"><input required type="date" value={f.dateOfBirth} onChange={set('dateOfBirth')} className={campo} /></Rotulo>
          <Rotulo t="Tipo de documento"><select value={f.documentType} onChange={set('documentType')} className={campo}><option>RG</option><option>CNH</option></select></Rotulo>
          <Rotulo t="Número do documento"><input required value={f.documentNumber} onChange={set('documentNumber')} className={campo} /></Rotulo>
          <label className="flex items-start gap-2 self-end text-sm text-ardosia-escuro"><input type="checkbox" checked={f.consent} onChange={set('consent')} className="mt-1 h-4 w-4 accent-ouro" />
            O hóspede autorizou o uso dos dados para o check-in (obrigatório).</label>
          <div className="md:col-span-2"><Erro m={erro} /><Botao disabled={ocupado || !f.consent}>Cadastrar hóspede</Botao></div>
        </form>
      )}
      {!aberto && <Erro m={erro} />}
      <Tabela cols={['Nome', 'CPF', 'Nascimento', 'Documento', '']} vazio="Nenhum hóspede encontrado."
        linhas={filtrados.map((g) => [<span key="n" className="font-medium text-ardosia-escuro">{g.fullName}</span>, g.cpfMasked, dt(g.dateOfBirth), `${g.documentType} ${g.documentNumberMasked}`,
          <Botao key="x" cor="perigo" disabled={ocupado} onClick={() => confirm(`Excluir ${g.fullName}?`) && rodar(() => api(`/guests/${g.id}`, { method: 'DELETE' }))}><I.Lixeira className="h-4 w-4" />Excluir</Botao>])} />
    </>
  );
}

export function Estadias({ dados, recarregar }) {
  const { erro, ocupado, rodar } = useAcao(recarregar);
  const [f, setF] = useState({ hotelId: '', arrivalDate: '', departureDate: '' });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  return (
    <>
      <Titulo icone={I.Calendario} t="Estadias" sub="Escolha o hotel e as datas de chegada e saída." />
      <form onSubmit={(e) => { e.preventDefault(); rodar(() => api('/stays', { method: 'POST', body: f })); }} className={`mb-6 grid gap-4 md:grid-cols-4 ${cartao}`}>
        <Rotulo t="Hotel"><select required value={f.hotelId} onChange={set('hotelId')} className={campo}><option value="">Selecione</option>{dados.hotels.map((h) => <option key={h.id} value={h.id}>{h.name}</option>)}</select></Rotulo>
        <Rotulo t="Chegada"><input required type="date" value={f.arrivalDate} onChange={set('arrivalDate')} className={campo} /></Rotulo>
        <Rotulo t="Saída"><input required type="date" value={f.departureDate} onChange={set('departureDate')} className={campo} /></Rotulo>
        <div className="self-end"><Botao disabled={ocupado}>Criar estadia</Botao></div>
        <div className="md:col-span-4"><Erro m={erro} /></div>
      </form>
      <Tabela cols={['Hotel', 'Chegada', 'Saída', 'Situação', '']} vazio="Nenhuma estadia criada."
        linhas={dados.stays.map((s) => [<span key="h" className="font-medium text-ardosia-escuro">{dados.hotels.find((h) => h.id === s.hotelId)?.name ?? ''}</span>, dt(s.arrivalDate), dt(s.departureDate), <Estado key="e" s={s.status} />,
          <Botao key="x" cor="perigo" disabled={ocupado} onClick={() => confirm('Excluir esta estadia?') && rodar(() => api(`/stays/${s.id}`, { method: 'DELETE' }))}><I.Lixeira className="h-4 w-4" />Excluir</Botao>])} />
    </>
  );
}

export function Fichas({ dados, recarregar }) {
  const { erro, ocupado, rodar } = useAcao(recarregar);
  const [f, setF] = useState({ stayId: '', guestId: '' });
  const [filtro, setFiltro] = useState('pend');
  const [manual, setManual] = useState(false);
  const [completa, setCompleta] = useState(null); // null = fechado; 'nova' ou { ficha, hospede } para completar uma ficha que já existe
  const [ok, setOk] = useState('');
  const [okFicha, setOkFicha] = useState(null); // id da ficha que acabou de ser salva: o aviso de sucesso oferece imprimi-la
  const [imprimir, setImprimir] = useState(null); // id da ficha aberta para impressão
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const hospedeDe = (id) => dados.guests.find((g) => g.id === id);
  const ord = [...dados.fnrh].sort((a, b) => Number(b.reviewRequired) - Number(a.reviewRequired));
  const incompleta = (x) => faltando(hospedeDe(x.guestId), x).length > 0;
  const filtros = {
    revisar: (x) => x.status === 'PENDING' && x.reviewRequired,
    pend: (x) => x.status === 'PENDING',
    incompletas: incompleta,
    todas: () => true,
  };
  const linhas = ord.filter(filtros[filtro]);
  const abas = [['revisar', 'Para revisar'], ['pend', 'Pendentes'], ['incompletas', 'Dados incompletos'], ['todas', 'Todas']];
  const dadosFnrh = (x) => {
    const falta = faltando(hospedeDe(x.guestId), x);
    return falta.length === 0
      ? <Selo tom="verde">Completa</Selo>
      : <span className="grid gap-1"><Selo tom="ambar">Faltam {falta.length}</Selo><span className="max-w-[14rem] text-xs text-ardosia/70">{falta.join(', ')}</span></span>;
  };
  const abrirNova = () => { setOk(''); setOkFicha(null); setManual(false); setCompleta('nova'); };
  const abrirCompletar = (x) => { setOk(''); setOkFicha(null); setManual(false); setCompleta({ ficha: x, hospede: hospedeDe(x.guestId) }); };
  return (
    <>
      <Titulo icone={I.FichaCheck} t="Fichas FNRH" sub="O recepcionista confere os dados antes de confirmar a ficha." />
      <div className="mb-6">
        <p className="mb-2 text-sm text-ardosia/80">As fichas do totem nascem sozinhas quando ele lê o documento, mas só com os dados básicos: use <strong>Completar dados</strong> para juntar o que a ficha oficial pede a mais (sexo, nacionalidade, CEP, procedência, destino e apartamento). Todo check-in já deixa a ficha salva aqui. Use <strong>Imprimir ficha</strong> para gerar a folha A4 (ou salvá-la em PDF). Para cadastrar tudo de uma vez, crie uma <strong>ficha completa</strong> (há um botão que preenche dados fictícios, para demonstrar).</p>
        <div className="flex flex-wrap gap-3">
          <Botao onClick={abrirNova} disabled={completa === 'nova'}><I.Mais className="h-4 w-4" />Nova ficha completa (FNRH)</Botao>
          <Botao cor="claro" onClick={() => setManual(!manual)}>{manual ? 'Fechar cadastro manual' : 'Criar ficha manualmente'}</Botao>
        </div>
      </div>
      {ok && (
        <div role="status" className="mb-4 flex flex-wrap items-center gap-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
          <span>{ok}</span>
          {okFicha && <Botao tam="p" cor="claro" onClick={() => setImprimir(okFicha)}><Impressora />Imprimir ficha</Botao>}
        </div>
      )}
      {imprimir && <FichaImpressao key={imprimir} id={imprimir} aoFechar={() => setImprimir(null)} />}
      {completa && (
        <FichaCompleta
          key={completa === 'nova' ? 'nova' : completa.ficha.id}
          dados={dados}
          recarregar={recarregar}
          existente={completa === 'nova' ? undefined : completa}
          aoFechar={(mensagem, fichaId) => { setCompleta(null); if (mensagem) { setOk(mensagem); setOkFicha(fichaId ?? null); } }}
        />
      )}
      {manual && (
      <form onSubmit={(e) => { e.preventDefault(); rodar(() => api('/fnrh-registrations', { method: 'POST', body: f })); }} className={`mb-6 grid gap-4 md:grid-cols-3 ${cartao}`}>
        <Rotulo t="Estadia"><select required value={f.stayId} onChange={set('stayId')} className={campo}><option value="">Selecione</option>{dados.stays.map((s) => <option key={s.id} value={s.id}>{nomeEstadia(s, dados.hotels)}</option>)}</select></Rotulo>
        <Rotulo t="Hóspede"><select required value={f.guestId} onChange={set('guestId')} className={campo}><option value="">Selecione</option>{dados.guests.map((g) => <option key={g.id} value={g.id}>{g.fullName}</option>)}</select></Rotulo>
        <div className="self-end"><Botao disabled={ocupado}>Criar ficha</Botao></div>
        <div className="md:col-span-3"><Erro m={erro} /></div>
      </form>
      )}
      {!manual && <Erro m={erro} />}
      <div className="mb-4 inline-flex flex-wrap rounded-full bg-white p-1 shadow-cartao ring-1 ring-ardosia/10" role="tablist">
        {abas.map(([id, nome]) => (
          <button key={id} role="tab" aria-selected={filtro === id} onClick={() => setFiltro(id)}
            className={`rounded-full px-4 py-1.5 text-sm font-semibold transition ${filtro === id ? 'bg-ardosia text-white' : 'text-ardosia hover:bg-ardosia-claro'}`}>
            {nome} <span className={`ml-1 text-xs ${filtro === id ? 'text-ouro-claro' : 'text-ardosia/60'}`}>{dados.fnrh.filter(filtros[id]).length}</span>
          </button>
        ))}
      </div>
      <Tabela cols={['Hóspede', 'Estadia', 'Situação', 'Rosto', 'Dados FNRH', 'Ação']} vazio="Nenhuma ficha neste filtro."
        linhas={linhas.map((x) => [<span key="n" className="font-medium text-ardosia-escuro">{hospedeDe(x.guestId)?.fullName ?? ''}</span>, nomeEstadia(dados.stays.find((s) => s.id === x.stayId) ?? {}, dados.hotels), situacao(x), <Rosto key="r" f={x} />, <span key="d">{dadosFnrh(x)}</span>,
          <div key="a" className="flex flex-wrap gap-2">
            <Botao tam="p" cor="claro" onClick={() => setImprimir(x.id)}><Impressora />Imprimir ficha</Botao>
            {hospedeDe(x.guestId) && (
              <Botao tam="p" cor="claro" disabled={ocupado} onClick={() => abrirCompletar(x)}><I.FichaCheck className="h-4 w-4" />{x.pmsStatus === 'SENT' ? 'Ver dados' : 'Completar dados'}</Botao>
            )}
            {(x.facialResult === 'REVISAR' || x.facialResult === 'DIFERENTE') && !x.facialConfirmedManually && (
              <Botao tam="p" cor="claro" disabled={ocupado} onClick={() => confirmarRosto(x, rodar)}><I.Rosto className="h-4 w-4" />Confirmar rosto</Botao>
            )}
            {x.status === 'PENDING' ? <Botao tam="p" cor="ouro" disabled={ocupado} onClick={() => confirmar(x, rodar)}><I.Check className="h-4 w-4" />Confirmar</Botao>
              : <Botao tam="p" cor="claro" disabled={ocupado} onClick={() => rodar(() => api(`/fnrh-registrations/${x.id}`, { method: 'PUT', body: { status: 'PENDING' } }))}>Voltar a pendente</Botao>}
            <Botao tam="p" cor="perigo" disabled={ocupado} onClick={() => confirm('Excluir esta ficha?') && rodar(() => api(`/fnrh-registrations/${x.id}`, { method: 'DELETE' }))}><I.Lixeira className="h-4 w-4" />Excluir</Botao>
          </div>])} />
    </>
  );
}

export function Hoteis({ dados, recarregar, admin }) {
  const { erro, ocupado, rodar } = useAcao(recarregar);
  const [nome, setNome] = useState('');
  return (
    <>
      <section className="relative mb-6 overflow-hidden rounded-2xl shadow-cartao">
        <img src="/img/hotel-dia.jpg" alt="Fachada do hotel durante o dia" className="h-40 w-full object-cover" />
        <div className="absolute inset-0 flex items-end bg-gradient-to-t from-ardosia-escuro/85 to-transparent p-5">
          <h1 className="font-titulo text-2xl font-extrabold text-white">Hotéis</h1>
        </div>
      </section>
      {admin ? (
        <form onSubmit={async (e) => { e.preventDefault(); if (await rodar(() => api('/hotels', { method: 'POST', body: { name: nome } }))) setNome(''); }} className="mb-4 flex gap-3">
          <input required aria-label="Nome do hotel" placeholder="Nome do hotel" value={nome} onChange={(e) => setNome(e.target.value)} className={`${campo} min-w-0 flex-1`} />
          <Botao disabled={ocupado}><I.Mais className="h-4 w-4" />Adicionar hotel</Botao>
        </form>
      ) : <p className="mb-4 text-sm text-ardosia/80">Só administradores cadastram ou removem hotéis.</p>}
      <Erro m={erro} />
      <Tabela cols={admin ? ['Hotel', ''] : ['Hotel']} vazio="Nenhum hotel cadastrado."
        linhas={dados.hotels.map((h) => admin
          ? [<span key="n" className="font-medium text-ardosia-escuro">{h.name}</span>, <Botao key="x" cor="perigo" disabled={ocupado} onClick={() => confirm(`Excluir ${h.name}?`) && rodar(() => api(`/hotels/${h.id}`, { method: 'DELETE' }))}><I.Lixeira className="h-4 w-4" />Excluir</Botao>]
          : [<span key="n" className="font-medium text-ardosia-escuro">{h.name}</span>])} />
    </>
  );
}

/* ---------- telas só do administrador ---------- */
const PERFIL = { ADMIN: ['Administrador', 'ouro'], TOTEM: ['Totem', 'cinza'] };

export function Usuarios() {
  const [lista, setLista] = useState([]);
  const [f, setF] = useState({ username: '', password: '', role: 'RECEPCIONISTA' });
  const carregar = async () => setLista(await api('/users'));
  const { erro, ocupado, rodar } = useAcao(carregar);
  useEffect(() => { rodar(async () => {}); }, []);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  return (
    <>
      <Titulo icone={I.Pessoa} t="Usuários" sub="Crie um usuário RECEPCIONISTA só para o totem, em vez de usar o admin." />
      <form onSubmit={async (e) => { e.preventDefault(); if (await rodar(() => api('/users', { method: 'POST', body: f }))) setF({ username: '', password: '', role: 'RECEPCIONISTA' }); }} className={`mb-6 grid gap-4 md:grid-cols-4 ${cartao}`}>
        <Rotulo t="Usuário (3 a 60 caracteres)"><input required minLength={3} value={f.username} onChange={set('username')} className={campo} /></Rotulo>
        <Rotulo t="Senha (mínimo 8)"><input required type="password" minLength={8} value={f.password} onChange={set('password')} className={campo} /></Rotulo>
        <Rotulo t="Perfil"><select value={f.role} onChange={set('role')} className={campo}><option value="RECEPCIONISTA">Recepcionista</option><option value="TOTEM">Totem (autoatendimento)</option><option value="ADMIN">Administrador</option></select></Rotulo>
        <div className="self-end"><Botao disabled={ocupado}>Criar usuário</Botao></div>
        <div className="md:col-span-4"><Erro m={erro} /></div>
      </form>
      <Tabela cols={['Usuário', 'Perfil', 'Situação', 'Criado em', '']} vazio="Nenhum usuário."
        linhas={lista.map((u) => {
          const [nomePerfil, tom] = PERFIL[u.role] ?? ['Recepcionista', 'cinza'];
          return [<span key="n" className="font-medium text-ardosia-escuro">{u.username}</span>, <Selo key="p" tom={tom}>{nomePerfil}</Selo>, <Selo key="s" tom={u.active ? 'verde' : 'cinza'}>{u.active ? 'Ativo' : 'Desativado'}</Selo>, new Date(u.createdAt).toLocaleString('pt-BR'),
            u.active && <Botao key="x" cor="perigo" disabled={ocupado} onClick={() => confirm(`Desativar ${u.username}?`) && rodar(() => api(`/users/${u.id}`, { method: 'DELETE' }))}>Desativar</Botao>];
        })} />
    </>
  );
}

export function Auditoria() {
  const [lista, setLista] = useState([]);
  const [aviso, setAviso] = useState('');
  const carregar = async () => setLista(await api('/audit?limit=100'));
  const { erro, ocupado, rodar } = useAcao(carregar);
  useEffect(() => { rodar(async () => {}); }, []);
  return (
    <>
      <Titulo icone={I.Escudo} t="Auditoria e privacidade" sub="Quem leu ou alterou dados pessoais, e quando (últimos 100 registros)." />
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <Botao cor="claro" disabled={ocupado} onClick={() => rodar(async () => {})}><I.Atualizar className="h-4 w-4" />Atualizar</Botao>
        <Botao cor="claro" disabled={ocupado} onClick={async () => { if (confirm('Anonimizar os hóspedes com prazo de retenção vencido?')) { const r = await rodar(async () => { const x = await api('/privacy/retention/run', { method: 'POST' }); setAviso(`${x.anonymizedGuests} hóspede(s) anonimizado(s). Prazo de retenção: ${x.retentionDays} dias.`); }); if (!r) setAviso(''); } }}>Rodar retenção de dados</Botao>
        {aviso && <span className="text-sm font-medium text-emerald-800">{aviso}</span>}
      </div>
      <Erro m={erro} />
      <Tabela cols={['Quando', 'Usuário', 'Ação', 'Recurso', 'Identificador']} vazio="Nenhum registro."
        linhas={lista.map((a) => [new Date(a.occurredAt).toLocaleString('pt-BR'), <span key="u" className="font-medium text-ardosia-escuro">{a.username}</span>, <code key="a" className="rounded bg-ardosia-claro px-1.5 py-0.5 text-xs text-ardosia">{a.action}</code>, a.resourceType, <span key="i" className="font-mono text-xs text-ardosia/70">{String(a.resourceId ?? '').slice(0, 8)}</span>])} />
    </>
  );
}
