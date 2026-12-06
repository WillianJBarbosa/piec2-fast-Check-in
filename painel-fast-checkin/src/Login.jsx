import { useState } from 'react';
import { api, DEMO, URL_SITE } from './api';
import * as I from './icons.jsx';
import { Erro, campo } from './ui.jsx';

const PONTOS = [
  [I.FichaCheck, 'Fichas FNRH prontas para conferir'],
  [I.Rosto, 'Resultado da comparação facial do hóspede'],
  [I.Escudo, 'Registro de quem acessou dados pessoais'],
];

export function Login({ onLogin }) {
  const [f, setF] = useState({ username: '', password: '' });
  const [erro, setErro] = useState('');
  const [carregando, setCarregando] = useState(false);
  const [ver, setVer] = useState(false);

  async function entrar(e) {
    e.preventDefault();
    setCarregando(true); setErro('');
    try { onLogin({ ...(await api('/auth/login', { method: 'POST', body: f })), username: f.username }); }
    catch (err) { setErro(err.status === 401 ? 'Usuário ou senha incorretos.' : err.message); }
    finally { setCarregando(false); }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.15fr_1fr]">
      <div className="relative hidden overflow-hidden bg-ardosia-escuro lg:block">
        <img src="/img/saguao-totem.jpg" alt="Hóspede usando o totem de check-in no saguão do hotel" className="absolute inset-0 h-full w-full object-cover object-[65%_50%]" />
        <div className="padrao-topo absolute inset-0 bg-gradient-to-t from-ardosia-escuro via-ardosia-escuro/70 to-ardosia-escuro/15" />
        <a href={URL_SITE} className="absolute left-10 top-8 inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-2 text-sm text-white backdrop-blur transition hover:bg-white/20">
          <I.Voltar className="h-4 w-4" />Voltar ao site
        </a>
        <div className="absolute inset-x-0 bottom-0 p-10 text-white xl:p-14">
          <p className="font-logo text-5xl leading-none">Fast Check-In</p>
          <p className="mt-4 max-w-md font-titulo text-xl font-bold leading-snug">Check-in rápido para o hóspede, conferência tranquila para a recepção.</p>
          <ul className="mt-6 grid gap-3 text-sm text-white/90">
            {PONTOS.map(([Icone, texto]) => (
              <li key={texto} className="flex items-center gap-3">
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-ouro/90 text-ardosia-escuro"><Icone className="h-4 w-4" /></span>
                {texto}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="flex flex-col justify-center px-6 py-10 sm:px-16">
        <a href={URL_SITE} className="mb-8 inline-flex w-fit items-center gap-2 text-sm font-medium text-ardosia underline-offset-4 hover:underline lg:hidden">
          <I.Voltar className="h-4 w-4" />Voltar ao site
        </a>
        <form onSubmit={entrar} className="mx-auto flex w-full max-w-md flex-col gap-5">
          <div>
            <p className="font-logo text-3xl leading-none text-ardosia lg:hidden">Fast Check-In</p>
            <h1 className="mt-4 font-titulo text-3xl font-extrabold text-ardosia-escuro lg:mt-0">Área do cliente</h1>
            <p className="mt-2 text-sm text-ardosia/80">Entre com o usuário da recepção ou da administração.</p>
          </div>
          {DEMO && (
            <p role="status" className="rounded-lg border border-ouro/50 bg-ouro/15 px-3 py-2 text-sm text-ouro-escuro">
              Modo demonstração: entre com qualquer usuário e senha. Use <strong>admin</strong> para ver também as telas de administração.
            </p>
          )}
          <Erro m={erro} />
          <label className="grid gap-1.5 text-sm font-medium text-ardosia-escuro">Usuário
            <span className="relative">
              <I.Pessoa className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ardosia/60" />
              <input required autoFocus value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} autoComplete="username" className={`${campo} pl-9`} />
            </span>
          </label>
          <label className="grid gap-1.5 text-sm font-medium text-ardosia-escuro">Senha
            <span className="relative">
              <I.Cadeado className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ardosia/60" />
              <input required type={ver ? 'text' : 'password'} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} autoComplete="current-password" className={`${campo} px-9`} />
              <button type="button" onClick={() => setVer((v) => !v)} aria-label={ver ? 'Esconder a senha' : 'Mostrar a senha'} aria-pressed={ver}
                className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-ardosia/70 hover:text-ardosia">
                {ver ? <I.OlhoRiscado className="h-4 w-4" /> : <I.Olho className="h-4 w-4" />}
              </button>
            </span>
          </label>
          <button disabled={carregando} className="rounded-lg bg-ardosia px-4 py-3 font-bold text-white transition hover:bg-ardosia-escuro focus:outline-none focus-visible:ring-4 focus-visible:ring-ouro/40 disabled:opacity-60">
            {carregando ? 'Entrando…' : 'Entrar'}
          </button>
          <p className="text-center text-sm text-ardosia/80">
            Ainda não tem conta?{' '}
            <a href={`${URL_SITE}/cadastro`} className="font-medium text-ardosia underline underline-offset-4">Criar conta</a>
          </p>
        </form>
      </div>
    </div>
  );
}
