import { planos } from '../content.js';
import { economia, formatarMoeda, valorPorMes } from '../planos.js';
import { Link } from '../router.js';
import { cadastroFeito, obter } from '../cadastro.js';
import Rodape from '../components/Rodape.jsx';
import Reveal from '../components/Reveal.jsx';
import { Check, Seta } from '../components/Icons.jsx';

// Ao passar o mouse (ou focar com o teclado) a cor do plano "enche" o cartão de baixo para cima.
export default function Planos() {
  const conta = obter();
  // Sem conta criada, "Assinar" leva primeiro ao cadastro (que volta para o pagamento com o plano já escolhido).
  const destino = (id) => (cadastroFeito() ? `/pagamento?plano=${id}` : `/cadastro?plano=${id}`);
  return (
    <>
      <main className="relative min-h-screen bg-fundo py-16 md:py-24">
        {/* Fundo: foto nítida nas laterais e levemente borrada (com um véu branco) atrás dos planos.
            A camada acompanha a rolagem (sticky) para a foto caber na tela. Ajustes em index.css (.mascara-centro). */}
        <div aria-hidden="true" className="absolute inset-0">
          <div className="sticky top-0 h-screen w-full">
            <img src={planos.fundo} alt="" className="absolute inset-0 h-full w-full object-cover object-left" />
            <div className="mascara-centro absolute inset-0 overflow-hidden">
              <img src={planos.fundo} alt="" className="h-full w-full scale-105 object-cover object-left blur-[6px]" />
              <div className="absolute inset-0 bg-white/40" />
            </div>
          </div>
        </div>
        <div className="relative mx-auto max-w-[1000px] px-5">
          <Reveal className="mx-auto max-w-[760px] text-center">
            <p className="text-sm font-medium uppercase tracking-widest text-neutral-600">{planos.eyebrow}</p>
            <h1 className="mt-3 font-titulo text-4xl font-extrabold leading-tight text-tinta md:text-5xl">{planos.titulo}</h1>
            <p className="mt-5 text-base text-neutral-800">{planos.subtitulo}</p>
            {conta && (
              <p className="mt-4 inline-block rounded bg-white/80 px-4 py-2 text-sm text-neutral-900" role="status">
                Conta de <strong>{conta.usuario}</strong> pronta. Falta escolher o plano e fazer o pagamento.
              </p>
            )}
          </Reveal>

          <div className="mt-14 grid items-stretch gap-6 md:grid-cols-3">
            {planos.lista.map((p, i) => {
              const desconto = economia(p);
              return (
                <Reveal key={p.id} as="div" tipo="cima" atraso={i * 150} className="h-full">
                  <article className="group relative h-full overflow-hidden rounded-2xl bg-white shadow-md transition duration-500 hover:-translate-y-2 hover:shadow-2xl focus-within:-translate-y-2 focus-within:shadow-2xl motion-reduce:transition-none">
                    <div
                      aria-hidden="true"
                      className={`absolute inset-0 origin-bottom scale-y-0 transition-transform duration-500 ease-out group-hover:scale-y-100 group-focus-within:scale-y-100 motion-reduce:transition-none ${p.cor.fundo}`}
                    />
                    <div className="relative z-10 flex h-full flex-col p-7 text-tinta transition-colors duration-500 group-hover:text-white group-focus-within:text-white motion-reduce:transition-none">
                      <div className="flex items-center justify-between gap-3">
                        <h2 className="font-titulo text-[22px] font-bold">{p.nome}</h2>
                        {desconto > 0 && (
                          <span className="whitespace-nowrap rounded-full bg-neutral-900/10 px-2.5 py-1 text-[13px] font-medium transition-colors duration-500 group-hover:bg-white/20 group-focus-within:bg-white/20">
                            Economize {desconto}%
                          </span>
                        )}
                      </div>

                      <p className="mt-6 font-titulo text-4xl font-extrabold leading-none md:text-[34px] lg:text-[38px]">
                        {formatarMoeda(valorPorMes(p))}
                        <span className="text-lg font-normal opacity-80"> /mês</span>
                      </p>
                      <p className="mt-2 text-sm opacity-80">
                        {p.meses === 1 ? p.cobranca : `${formatarMoeda(p.valor)} ${p.cobranca}`}
                      </p>

                      <ul className="mt-8 flex-1 space-y-3 text-[15px]">
                        {planos.recursos.map((r) => (
                          <li key={r} className="flex items-start gap-3">
                            <Check className="mt-0.5 h-5 w-5 shrink-0" />
                            <span>{r}</span>
                          </li>
                        ))}
                      </ul>

                      <Link
                        href={destino(p.id)}
                        className={`mt-10 block rounded-md bg-neutral-800 px-6 py-3.5 text-center font-medium text-white transition-colors duration-500 group-hover:bg-white group-focus-within:bg-white motion-reduce:transition-none ${p.cor.botao}`}
                      >
                        Assinar plano {p.nome.toLowerCase()}
                      </Link>
                    </div>
                  </article>
                </Reveal>
              );
            })}
          </div>

          <div className="mt-12 text-center">
            <Link
              href="/"
              className="inline-flex items-center gap-3 rounded-md bg-white px-8 py-3.5 font-medium text-tinta shadow-lg transition duration-300 hover:-translate-y-0.5 hover:bg-neutral-100 hover:shadow-xl"
            >
              <Seta className="h-4 w-4 rotate-180" />
              Voltar à página inicial
            </Link>
          </div>
        </div>
      </main>
      <Rodape variante="tema" />
    </>
  );
}
