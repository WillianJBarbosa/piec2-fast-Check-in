import { useState } from 'react';
import { cadastro as texto, cliente } from '../content.js';
import { achar } from '../planos.js';
import { VAZIO, guardar, obter, validar } from '../cadastro.js';
import { navegar, useRota } from '../router.js';
import Campo from '../components/Campo.jsx';
import Rodape from '../components/Rodape.jsx';
import Reveal from '../components/Reveal.jsx';

const ETAPAS = ['Conta', 'Plano', 'Pagamento'];

// Primeira etapa: dados de quem vai usar o painel. Nada é enviado agora: os dados ficam na memória da página
// (cadastro.js) e a conta só é criada na API quando o pagamento (simulado) é concluído.
export default function Cadastro() {
  const rota = useRota();
  const plano = achar(new URLSearchParams(rota.busca).get('plano'));
  const [dados, setDados] = useState(() => ({ ...VAZIO, ...(obter() ?? {}) }));
  const [tocados, setTocados] = useState({});
  const [verSenha, setVerSenha] = useState(false);

  const erros = validar(dados);
  const mostrar = (campo) => (tocados[campo] ? erros[campo] : '');
  const mudar = (campo) => (e) => setDados((d) => ({ ...d, [campo]: e.target.value }));
  const sair = (campo) => () => setTocados((t) => ({ ...t, [campo]: true }));

  function enviar(e) {
    e.preventDefault();
    if (Object.keys(erros).length > 0) {
      setTocados({ nome: true, email: true, usuario: true, senha: true, confirmacao: true, aceite: true });
      return;
    }
    guardar(dados);
    navegar(plano ? `/pagamento?plano=${plano.id}` : '/planos');
  }

  return (
    <>
      <main className="bg-fundo py-12 md:py-20">
        <div className="mx-auto max-w-[620px] px-5">
          <Reveal className="rounded-2xl bg-white p-6 shadow-md md:p-10">
            <ol className="mb-6 flex items-center gap-2 text-sm" aria-label="Etapas do cadastro">
              {ETAPAS.map((etapa, i) => (
                <li key={etapa} aria-current={i === 0 ? 'step' : undefined} className="flex items-center gap-2">
                  <span
                    className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold ${
                      i === 0 ? 'bg-ardosia text-white' : 'bg-neutral-200 text-neutral-700'
                    }`}
                  >
                    {i + 1}
                  </span>
                  <span className={i === 0 ? 'font-medium text-tinta' : 'text-neutral-600'}>{etapa}</span>
                  {i < ETAPAS.length - 1 && <span aria-hidden="true" className="mx-1 h-px w-6 bg-neutral-300" />}
                </li>
              ))}
            </ol>

            <h1 className="font-titulo text-3xl font-extrabold text-tinta">{texto.titulo}</h1>
            <p className="mt-3 text-neutral-800">{texto.subtitulo}</p>

            <form onSubmit={enviar} noValidate className="mt-8 space-y-5">
              <Campo
                id="cadastro-nome" rotulo="Nome completo" type="text" autoComplete="name"
                value={dados.nome} onChange={mudar('nome')} onBlur={sair('nome')} erro={mostrar('nome')}
              />
              <Campo
                id="cadastro-email" rotulo="E-mail" type="email" autoComplete="email"
                value={dados.email} onChange={mudar('email')} onBlur={sair('email')} erro={mostrar('email')}
              />
              <Campo
                id="cadastro-usuario" rotulo="Usuário" type="text" autoComplete="username" autoCapitalize="none"
                dica="É com este usuário que você vai entrar no painel."
                value={dados.usuario} onChange={mudar('usuario')} onBlur={sair('usuario')} erro={mostrar('usuario')}
              />
              <Campo
                id="cadastro-senha" rotulo="Senha" type={verSenha ? 'text' : 'password'} autoComplete="new-password"
                dica="Pelo menos 8 caracteres."
                value={dados.senha} onChange={mudar('senha')} onBlur={sair('senha')} erro={mostrar('senha')}
              />
              <Campo
                id="cadastro-confirmacao" rotulo="Repita a senha" type={verSenha ? 'text' : 'password'} autoComplete="new-password"
                value={dados.confirmacao} onChange={mudar('confirmacao')} onBlur={sair('confirmacao')} erro={mostrar('confirmacao')}
              />
              <label className="flex items-center gap-2 text-sm text-neutral-800">
                <input type="checkbox" checked={verSenha} onChange={(e) => setVerSenha(e.target.checked)} className="h-4 w-4" />
                Mostrar a senha
              </label>

              <div>
                <label className="flex items-start gap-3 text-sm text-neutral-800">
                  <input
                    id="cadastro-aceite" type="checkbox" checked={dados.aceite}
                    onChange={(e) => setDados((d) => ({ ...d, aceite: e.target.checked }))} onBlur={sair('aceite')}
                    aria-invalid={mostrar('aceite') ? 'true' : 'false'}
                    aria-describedby={mostrar('aceite') ? 'cadastro-aceite-erro' : undefined}
                    className="mt-0.5 h-4 w-4 shrink-0"
                  />
                  <span>{texto.aceite}</span>
                </label>
                {mostrar('aceite') && (
                  <p id="cadastro-aceite-erro" role="alert" className="mt-1 text-sm text-red-700">{mostrar('aceite')}</p>
                )}
              </div>

              <button type="submit" className="w-full rounded-md bg-ardosia px-6 py-4 text-base font-medium text-white transition hover:bg-neutral-700">
                {plano ? texto.botaoPagamento : texto.botao}
              </button>
            </form>

            <p className="mt-6 text-center text-sm text-neutral-700">
              {texto.jaTenho}?{' '}
              <a href={cliente.href} className="font-medium text-ardosia underline underline-offset-2">Entrar no painel</a>
            </p>
          </Reveal>
        </div>
      </main>
      <Rodape />
    </>
  );
}
