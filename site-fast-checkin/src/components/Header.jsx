import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { cliente, conta, marca, menu } from '../content.js';
import { Link, useRota } from '../router.js';
import { Menu, Fechar } from './Icons.jsx';

/*
  Cabeçalho único do site (fica no lugar ao trocar de página, por isso a barra das abas desliza de uma aba para a outra).

  variante:
    'foto'   - por cima da foto da página inicial (degradê branco transparente)
    'tema'   - página de planos: vinho e dourado, as cores do tapete e dos detalhes da foto de fundo
    'solido' - fundo branco (pagamento e página não encontrada)

  Para mudar as cores do tema, edite vinho / ouro / creme em tailwind.config.js.
*/
const ESTILO = {
  foto: {
    posicao: 'absolute inset-x-0 top-0',
    logo: 'text-neutral-900',
    aba: 'text-neutral-900',
    abaAlvo: 'text-neutral-900',
    barra: 'bg-neutral-900',
    botao: 'text-neutral-900',
    painel: 'bg-white/95 text-neutral-900',
    divisor: 'border-neutral-200',
    cliente: 'bg-neutral-900 text-white hover:bg-neutral-700',
    conta: 'border-2 border-neutral-900 text-neutral-900 hover:bg-neutral-900 hover:text-white',
  },
  tema: {
    posicao: 'relative',
    logo: 'text-creme',
    aba: 'text-creme/80',
    abaAlvo: 'text-ouro-claro',
    barra: 'bg-ouro',
    botao: 'text-creme',
    painel: 'bg-vinho-escuro text-creme',
    divisor: 'border-creme/15',
    cliente: 'bg-ouro text-vinho-escuro hover:bg-ouro-claro',
    conta: 'border-2 border-ouro text-ouro-claro hover:bg-ouro hover:text-vinho-escuro',
  },
  solido: {
    posicao: 'relative',
    logo: 'text-neutral-900',
    aba: 'text-neutral-900',
    abaAlvo: 'text-neutral-900',
    barra: 'bg-neutral-900',
    botao: 'text-neutral-900',
    painel: 'bg-white text-neutral-900',
    divisor: 'border-neutral-200',
    cliente: 'bg-neutral-900 text-white hover:bg-neutral-700',
    conta: 'border-2 border-neutral-900 text-neutral-900 hover:bg-neutral-900 hover:text-white',
  },
};

export default function Header({ variante = 'foto' }) {
  const e = ESTILO[variante] ?? ESTILO.solido;
  const rota = useRota();
  const [aberto, setAberto] = useState(false);

  // Aba que está no endereço atual e aba sob o mouse/teclado: a barra vai até a aba de destino.
  const indiceAtivo = menu.findIndex((item) => item.rotas && item.rotas.includes(rota.caminho));
  const [foco, setFoco] = useState(null);
  const alvo = foco ?? indiceAtivo;

  const lista = useRef(null);
  const itens = useRef([]);
  const [barra, setBarra] = useState({ x: 0, largura: 0, visivel: false });
  const [animar, setAnimar] = useState(false); // só anima depois da primeira medida (a barra não "voa" ao abrir a página)

  useLayoutEffect(() => {
    function medir() {
      const el = itens.current[alvo];
      if (!el) {
        setBarra((b) => ({ ...b, visivel: false }));
        return;
      }
      setBarra({ x: el.offsetLeft, largura: el.offsetWidth, visivel: true });
    }
    medir();
    const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(medir) : null;
    if (ro && lista.current) ro.observe(lista.current);
    // a fonte baixada muda a largura dos textos: mede de novo quando terminar de carregar
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(medir);
    window.addEventListener('resize', medir);
    return () => {
      if (ro) ro.disconnect();
      window.removeEventListener('resize', medir);
    };
  }, [alvo]);

  useEffect(() => {
    const id = window.requestAnimationFrame(() => setAnimar(true));
    return () => window.cancelAnimationFrame(id);
  }, []);

  // trocou de página: fecha o menu do celular
  useEffect(() => setAberto(false), [rota.caminho]);

  const camada = (ativa, classes) => (
    <span
      aria-hidden="true"
      className={`pointer-events-none absolute inset-0 transition-opacity duration-500 motion-reduce:transition-none ${ativa ? 'opacity-100' : 'opacity-0'} ${classes}`}
    />
  );

  return (
    <header className={`entra-topo z-20 ${e.posicao}`}>
      {/* fundos que se misturam ao trocar de página */}
      {camada(variante === 'foto', 'bg-gradient-to-b from-white/60 to-transparent')}
      {camada(variante === 'solido', 'bg-white shadow-sm')}
      {camada(variante === 'tema', 'padrao-topo box-border border-b-[3px] border-ouro bg-vinho shadow-lg')}

      <div className="relative mx-auto flex max-w-[1250px] items-center justify-between px-5 py-5 md:py-8">
        <Link
          href="/"
          className={`whitespace-nowrap font-logo text-4xl font-medium tracking-tight transition-colors duration-500 lg:text-5xl ${e.logo}`}
        >
          {marca}
        </Link>

        <div className="hidden items-center gap-6 md:flex lg:gap-8">
          <nav aria-label="Principal">
            <ul
              ref={lista}
              className="relative flex items-center gap-6 text-[13px] font-medium lg:gap-8"
              onMouseLeave={() => setFoco(null)}
              onBlur={(ev) => {
                if (!ev.currentTarget.contains(ev.relatedTarget)) setFoco(null);
              }}
            >
              {menu.map((item, i) => (
                <li
                  key={item.rotulo}
                  ref={(el) => {
                    itens.current[i] = el;
                  }}
                  onMouseEnter={() => setFoco(i)}
                >
                  <Link
                    href={item.href}
                    onFocus={() => setFoco(i)}
                    className={`block py-2 transition-colors duration-300 ${alvo === i ? e.abaAlvo : e.aba}`}
                    aria-current={i === indiceAtivo ? 'page' : undefined}
                  >
                    {item.rotulo}
                  </Link>
                </li>
              ))}
              {/* a barra que desliza entre as abas */}
              <span
                aria-hidden="true"
                className={`pointer-events-none absolute bottom-0 left-0 h-0.5 rounded-full ${e.barra} ${
                  animar ? 'transition-[transform,width,opacity,background-color] duration-300 ease-out motion-reduce:transition-none' : ''
                }`}
                style={{ transform: `translateX(${barra.x}px)`, width: barra.largura, opacity: barra.visivel ? 1 : 0 }}
              />
            </ul>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              href={conta.href}
              className={`rounded-full px-5 py-[6px] text-[13px] font-semibold transition-colors duration-300 ${e.conta}`}
            >
              {conta.rotulo}
            </Link>
            <a
              href={cliente.href}
              className={`rounded-full px-5 py-2 text-[13px] font-semibold transition-colors duration-300 ${e.cliente}`}
            >
              {cliente.rotulo}
            </a>
          </div>
        </div>

        <button
          type="button"
          className={`rounded p-1 md:hidden ${e.botao}`}
          aria-label={aberto ? 'Fechar menu' : 'Abrir menu'}
          aria-expanded={aberto}
          onClick={() => setAberto((v) => !v)}
        >
          {aberto ? <Fechar /> : <Menu />}
        </button>
      </div>

      {aberto && (
        <nav aria-label="Principal (celular)" className={`relative px-5 pb-4 shadow-lg md:hidden ${e.painel}`}>
          <ul className="flex flex-col text-base">
            {menu.map((item, i) => (
              <li key={item.rotulo} className={`border-b last:border-0 ${e.divisor}`}>
                <Link
                  href={item.href}
                  onClick={() => setAberto(false)}
                  className={`block py-3 ${i === indiceAtivo ? 'font-semibold' : ''}`}
                  aria-current={i === indiceAtivo ? 'page' : undefined}
                >
                  {item.rotulo}
                </Link>
              </li>
            ))}
          </ul>
          <Link
            href={conta.href}
            onClick={() => setAberto(false)}
            className={`mt-3 block rounded-full px-5 py-[10px] text-center text-base font-semibold ${e.conta}`}
          >
            {conta.rotulo}
          </Link>
          <a href={cliente.href} className={`mt-3 block rounded-full px-5 py-3 text-center text-base font-semibold ${e.cliente}`}>
            {cliente.rotulo}
          </a>
        </nav>
      )}
    </header>
  );
}
