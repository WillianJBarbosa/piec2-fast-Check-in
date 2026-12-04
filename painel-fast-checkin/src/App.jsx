import { useCallback, useEffect, useState } from 'react';
import { api, getAuth, setAuth, lista, DEMO, URL_SITE } from './api';
import { Login } from './Login';
import { Inicio, Hospedes, Estadias, Fichas, Hoteis, Usuarios, Auditoria } from './views';
import * as I from './icons.jsx';

const MENU = [['inicio', 'Início', I.Casa], ['hospedes', 'Hóspedes', I.Pessoas], ['estadias', 'Estadias', I.Calendario], ['fichas', 'Fichas FNRH', I.FichaCheck], ['hoteis', 'Hotéis', I.Predio]];
const ADMIN_MENU = [['usuarios', 'Usuários', I.Pessoa], ['auditoria', 'Auditoria', I.Escudo]];
const TELAS = { inicio: Inicio, hospedes: Hospedes, estadias: Estadias, fichas: Fichas, hoteis: Hoteis, usuarios: Usuarios, auditoria: Auditoria };

export default function App() {
  const [auth, setA] = useState(getAuth());
  const [tela, setTela] = useState('inicio');
  const [dados, setDados] = useState({ guests: [], stays: [], fnrh: [], hotels: [] });
  const [erro, setErro] = useState('');
  const [atualizadoEm, setAtualizadoEm] = useState(null);

  const carregar = useCallback(async () => {
    // Cada lista é carregada separada: se uma falhar, as outras continuam aparecendo.
    const rotas = [['guests', '/guests'], ['stays', '/stays'], ['fnrh', '/fnrh-registrations'], ['hotels', '/hotels']];
    const res = await Promise.allSettled(rotas.map(([, p]) => api(p).then(lista)));
    setDados((d) => {
      const novo = { ...d };
      res.forEach((r, i) => { if (r.status === 'fulfilled') novo[rotas[i][0]] = r.value; });
      return novo;
    });
    const falhas = res.map((r, i) => (r.status === 'rejected' ? `${rotas[i][1]}: ${r.reason.message}` : null)).filter(Boolean);
    setErro(falhas.join(' | '));
    setAtualizadoEm(new Date());
  }, []);
  useEffect(() => { if (auth) carregar(); }, [auth, carregar]);
  // Atualiza sozinho a cada 10 s, para as fichas novas do totem aparecerem.
  useEffect(() => {
    if (!auth) return;
    const t = setInterval(() => { if (!document.hidden) carregar(); }, 10000); // pausa com a aba escondida
    return () => clearInterval(t);
  }, [auth, carregar]);

  if (!auth) return <Login onLogin={(a) => { setAuth(a); setA(a); }} />;
  const admin = String(auth.role).includes('ADMIN');
  const Tela = TELAS[tela];
  const menu = admin ? [...MENU, ...ADMIN_MENU] : MENU;
  const aRevisar = dados.fnrh.filter((f) => f.status === 'PENDING' && f.reviewRequired).length;
  const usuario = auth.username || 'Usuário';
  const sair = () => { setAuth(null); setA(null); };
  const link = 'inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-white/80 transition hover:bg-white/10 hover:text-white';

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[17rem_1fr]">
      <aside className="padrao-topo flex flex-col gap-4 bg-ardosia-escuro p-5 text-white lg:sticky lg:top-0 lg:h-screen lg:gap-8 lg:p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="font-logo text-2xl leading-none">Fast Check-In</p>
            <p className="mt-1.5 text-[11px] font-medium uppercase tracking-[0.2em] text-ouro-claro">{admin ? 'Administração' : 'Recepção'}</p>
          </div>
          <button onClick={sair} aria-label="Sair" className="rounded-lg p-2 text-white/80 hover:bg-white/10 lg:hidden"><I.Sair /></button>
        </div>
        <nav className="flex gap-1 overflow-x-auto pb-1 lg:flex-1 lg:flex-col lg:overflow-visible lg:pb-0" aria-label="Principal">
          {menu.map(([id, nome, Icone]) => (
            <button key={id} onClick={() => setTela(id)} aria-current={tela === id ? 'page' : undefined}
              className={`flex items-center gap-3 whitespace-nowrap rounded-lg px-3 py-2.5 text-left text-sm font-medium transition ${tela === id ? 'bg-white/10 text-ouro-claro lg:shadow-[inset_3px_0_0_0_#e0a93a]' : 'text-white/80 hover:bg-white/5 hover:text-white'}`}>
              <Icone className="h-5 w-5 shrink-0" />
              {nome}
              {id === 'fichas' && aRevisar > 0 && <span className="ml-auto rounded-full bg-red-600 px-2 py-0.5 text-xs font-bold text-white">{aRevisar}</span>}
            </button>
          ))}
        </nav>
        <div className="hidden rounded-xl bg-white/5 p-4 lg:block">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-ouro font-bold uppercase text-ardosia-escuro">{usuario.slice(0, 1)}</span>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">{usuario}</p>
              <p className="text-xs text-white/70">{admin ? 'Administrador' : 'Recepcionista'}</p>
            </div>
          </div>
          <div className="mt-4 grid gap-1">
            <a href={URL_SITE} className={link}><I.Voltar className="h-4 w-4" />Voltar ao site</a>
            <button onClick={sair} className={link}><I.Sair className="h-4 w-4" />Sair</button>
          </div>
        </div>
      </aside>

      <div className="min-w-0">
        {DEMO && (
          <div role="status" className="bg-ouro px-5 py-2 text-center text-sm font-semibold text-ardosia-escuro">
            Modo demonstração: os dados são fictícios e nada é enviado a servidor algum.
          </div>
        )}
        <div className="flex items-center justify-end px-5 pt-5 text-xs text-ardosia/70 md:px-10">
          <span className="inline-flex items-center gap-2">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60 motion-reduce:animate-none" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
            </span>
            Atualização automática · última às {atualizadoEm ? atualizadoEm.toLocaleTimeString('pt-BR') : '…'}
          </span>
        </div>
        <main key={tela} className="tela-entra mx-auto min-w-0 max-w-[1200px] p-5 md:p-10 md:pt-4">
          {erro && <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{erro}</p>}
          <Tela dados={dados} recarregar={carregar} admin={admin} ir={setTela} usuario={usuario} />
          <div className="mt-10 flex gap-5 text-sm lg:hidden">
            <a href={URL_SITE} className="font-semibold text-ardosia underline underline-offset-4">Voltar ao site</a>
            <button onClick={sair} className="font-semibold text-ardosia underline underline-offset-4">Sair</button>
          </div>
        </main>
      </div>
    </div>
  );
}
