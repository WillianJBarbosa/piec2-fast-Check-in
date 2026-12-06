import { useState } from 'react';
import { cliente, pagamento, planos } from '../content.js';
import { achar, economia, formatarMoeda, valorPorMes } from '../planos.js';
import {
  cartaoDeTeste, formatarNumero, formatarValidade, soDigitos, ultimos4, validar,
} from '../pagamento.js';
import { criarConta } from '../api.js';
import { limpar, obter, paraApi } from '../cadastro.js';
import { Link, useRota } from '../router.js';
import Campo from '../components/Campo.jsx';
import Rodape from '../components/Rodape.jsx';
import Reveal from '../components/Reveal.jsx';

const VAZIO = { nome: '', numero: '', validade: '', cvv: '' };

// Página de pagamento SIMULADA. Os dados do cartão ficam só nesta tela (memória) e são apagados ao concluir.
// Ao concluir, a conta do cadastro (cadastro.js) é criada na API: só vão o plano e os dados da conta, nunca o cartão.
// Para cobrar de verdade, use os campos hospedados de um gateway (ex.: Stripe, Mercado Pago), nunca um formulário próprio.
export default function Pagamento() {
  const rota = useRota();
  const plano = achar(new URLSearchParams(rota.busca).get('plano'));
  const [dados, setDados] = useState(VAZIO);
  const [tocados, setTocados] = useState({});
  const [concluido, setConcluido] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const [erroApi, setErroApi] = useState(null);
  const cadastro = obter();

  const erros = validar(dados);
  const mostrar = (campo) => (tocados[campo] ? erros[campo] : '');
  const mudar = (campo, formatar = (v) => v) => (e) => setDados((d) => ({ ...d, [campo]: formatar(e.target.value) }));
  const sair = (campo) => () => setTocados((t) => ({ ...t, [campo]: true }));

  function usarTeste() {
    setDados(cartaoDeTeste());
    setTocados({});
  }

  async function enviar(e) {
    e.preventDefault();
    if (enviando) return;
    if (Object.keys(erros).length > 0) {
      setTocados({ nome: true, numero: true, validade: true, cvv: true });
      return;
    }
    setEnviando(true);
    setErroApi(null);
    try {
      const conta = await criarConta(paraApi(cadastro, plano.id));
      setConcluido({ plano, final: ultimos4(dados.numero), usuario: conta.username });
      limpar(); // apaga o cadastro (e a senha) da memória
      setDados(VAZIO); // apaga os dados do cartão da memória
      setTocados({});
    } catch (erro) {
      setErroApi(erro); // o cartão continua na tela para tentar de novo
    } finally {
      setEnviando(false);
    }
  }

  return (
    <>
      <main className="bg-fundo py-12 md:py-20">
        <div className="mx-auto max-w-[1100px] px-5">
          {!plano ? (
            <Reveal className="mx-auto max-w-[520px] rounded-2xl bg-white p-10 text-center shadow-md">
              <h1 className="font-titulo text-3xl font-extrabold text-tinta">{pagamento.titulo}</h1>
              <p className="mt-4 text-neutral-800">{pagamento.semPlano}</p>
              <Link href="/planos" className="mt-8 inline-block rounded bg-ardosia px-8 py-3 text-white hover:bg-neutral-700">Ver planos</Link>
            </Reveal>
          ) : !concluido && !cadastro ? (
            <Reveal className="mx-auto max-w-[520px] rounded-2xl bg-white p-10 text-center shadow-md">
              <h1 className="font-titulo text-3xl font-extrabold text-tinta">{pagamento.titulo}</h1>
              <p className="mt-4 text-neutral-800">{pagamento.semConta}</p>
              <Link href={`/cadastro?plano=${plano.id}`} className="mt-8 inline-block rounded bg-ardosia px-8 py-3 text-white hover:bg-neutral-700">{pagamento.criarConta}</Link>
            </Reveal>
          ) : concluido ? (
            <Reveal tipo="zoom" className="mx-auto max-w-[560px] rounded-2xl bg-white p-10 text-center shadow-md">
              <h1 className="font-titulo text-3xl font-extrabold text-tinta">{pagamento.concluidoTitulo}</h1>
              <p className="mt-4 text-lg text-neutral-800">
                Plano {concluido.plano.nome} · {formatarMoeda(concluido.plano.valor)}
              </p>
              <p className="mt-1 text-neutral-700">Cartão final {concluido.final}</p>
              <p className="mt-6 text-neutral-900">Usuário: <strong>{concluido.usuario}</strong></p>
              <p className="mt-2 text-sm text-neutral-800">{pagamento.concluidoPainel}</p>
              <p className="mt-6 rounded bg-fundo p-4 text-sm text-neutral-800" role="status">{pagamento.concluidoTexto}</p>
              <a href={cliente.href} className="mt-8 inline-block rounded bg-ardosia px-8 py-3 text-white hover:bg-neutral-700">{pagamento.entrarPainel}</a>
              <div className="mt-4">
                <Link href="/" className="text-sm underline underline-offset-2">Voltar à página inicial</Link>
              </div>
            </Reveal>
          ) : (
            <div className="grid gap-8 lg:grid-cols-[1.25fr_1fr]">
              <Reveal tipo="esquerda" className="rounded-2xl bg-white p-6 shadow-md md:p-10">
                <h1 className="font-titulo text-3xl font-extrabold text-tinta">{pagamento.titulo}</h1>

                <div className="mt-5 rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950" role="note">
                  <p>{pagamento.aviso}</p>
                  <button
                    type="button"
                    onClick={usarTeste}
                    className="mt-3 rounded bg-amber-900 px-4 py-2 text-sm font-medium text-white hover:bg-amber-950"
                  >
                    {pagamento.botaoTeste}
                  </button>
                </div>

                <form onSubmit={enviar} noValidate className="mt-8 space-y-5">
                  <Campo
                    id="cartao-nome" rotulo="Nome no cartão" type="text" autoComplete="cc-name"
                    value={dados.nome} onChange={mudar('nome', (v) => v.toUpperCase())} onBlur={sair('nome')}
                    erro={mostrar('nome')}
                  />
                  <Campo
                    id="cartao-numero" rotulo="Número do cartão" type="text" inputMode="numeric" autoComplete="cc-number"
                    placeholder="0000 0000 0000 0000"
                    value={dados.numero} onChange={mudar('numero', formatarNumero)} onBlur={sair('numero')}
                    erro={mostrar('numero')}
                  />
                  <div className="grid grid-cols-2 gap-5">
                    <Campo
                      id="cartao-validade" rotulo="Validade (MM/AA)" type="text" inputMode="numeric" autoComplete="cc-exp"
                      placeholder="MM/AA"
                      value={dados.validade} onChange={mudar('validade', formatarValidade)} onBlur={sair('validade')}
                      erro={mostrar('validade')}
                    />
                    <Campo
                      id="cartao-cvv" rotulo="Código de segurança" type="password" inputMode="numeric" autoComplete="cc-csc"
                      maxLength={4} placeholder="CVV"
                      value={dados.cvv} onChange={mudar('cvv', (v) => soDigitos(v).slice(0, 4))} onBlur={sair('cvv')}
                      erro={mostrar('cvv')}
                    />
                  </div>
                  {erroApi && (
                    <div role="alert" className="rounded border border-red-300 bg-red-50 p-4 text-sm text-red-800">
                      <p>{erroApi.message}</p>
                      {erroApi.status === 409 && (
                        <Link href={`/cadastro?plano=${plano.id}`} className="mt-2 inline-block font-medium underline underline-offset-2">{pagamento.corrigirCadastro}</Link>
                      )}
                    </div>
                  )}
                  <button
                    type="submit" disabled={enviando}
                    className="w-full rounded-md bg-ardosia px-6 py-4 text-base font-medium text-white transition hover:bg-neutral-700 disabled:opacity-60"
                  >
                    {enviando ? pagamento.criandoConta : `${pagamento.botaoPagar} · ${formatarMoeda(plano.valor)}`}
                  </button>
                </form>
              </Reveal>

              <Reveal tipo="direita" atraso={150} as="aside" className="h-fit rounded-2xl bg-ardosia p-6 text-white shadow-md md:p-10" aria-label="Resumo do pedido">
                <h2 className="font-titulo text-2xl font-bold">Resumo do pedido</h2>
                <dl className="mt-6 space-y-4 text-[15px]">
                  <div className="flex justify-between gap-4"><dt className="text-slate-200">Plano</dt><dd className="font-medium">{plano.nome}</dd></div>
                  <div className="flex justify-between gap-4"><dt className="text-slate-200">Período</dt><dd className="font-medium">{plano.meses === 1 ? '1 mês' : `${plano.meses} meses`}</dd></div>
                  <div className="flex justify-between gap-4"><dt className="text-slate-200">Valor por mês</dt><dd className="font-medium">{formatarMoeda(valorPorMes(plano))}</dd></div>
                  {economia(plano) > 0 && (
                    <div className="flex justify-between gap-4"><dt className="text-slate-200">Economia</dt><dd className="font-medium">{economia(plano)}%</dd></div>
                  )}
                </dl>
                <div className="mt-6 flex items-baseline justify-between border-t border-white/30 pt-6">
                  <span className="text-slate-200">Total</span>
                  <span className="font-titulo text-3xl font-extrabold">{formatarMoeda(plano.valor)}</span>
                </div>
                <ul className="mt-8 space-y-2 text-sm text-slate-200">
                  {planos.recursos.slice(0, 3).map((r) => <li key={r}>• {r}</li>)}
                </ul>
                <Link href="/planos" className="mt-8 inline-block text-sm underline underline-offset-2">Trocar de plano</Link>
              </Reveal>
            </div>
          )}
        </div>
      </main>
      <Rodape />
    </>
  );
}
