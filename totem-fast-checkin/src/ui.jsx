import { useLayoutEffect, useRef, useState } from 'react';
import { Icone, Svg } from './Icone';

const COR = {
  vinho: 'bg-vinho text-creme active:bg-vinho-escuro',
  ouro: 'bg-ouro text-vinho-escuro active:bg-ouro-claro',
  claro: 'border-4 border-vinho bg-white text-vinho active:bg-vinho/10',
  verde: 'bg-emerald-700 text-white active:bg-emerald-800',
};

/* Botão grande de toque. cor: vinho (principal), ouro (destaque), claro (secundário). */
export function Botao({ cor = 'vinho', className = '', ...p }) {
  return <button type="button" data-principal={cor === 'claro' ? undefined : ''} {...p} className={`flex min-h-16 items-center justify-center gap-3 rounded-2xl px-7 text-center font-titulo text-2xl font-extrabold leading-tight shadow-cartao transition-colors disabled:cursor-not-allowed disabled:opacity-45 max-sm:min-h-14 max-sm:px-4 max-sm:text-xl ${COR[cor]} ${className}`} />;
}

const TOM = {
  alerta: 'bg-amber-100 text-amber-950',
  erro: 'bg-red-50 text-red-900',
  info: 'bg-vinho/10 text-vinho-escuro',
  ok: 'bg-emerald-100 text-emerald-900',
};
export function Aviso({ tom = 'alerta', icone = 'alerta', titulo, children, ...p }) {
  return (
    <div role={tom === 'erro' || tom === 'alerta' ? 'alert' : 'status'} {...p} className={`flex w-full items-start gap-4 rounded-2xl p-5 text-xl leading-snug ${TOM[tom]} ${p.className ?? ''}`}>
      <Svg nome={icone} className="mt-0.5 h-9 w-9 shrink-0" />
      <div>{titulo && <p className="font-titulo text-2xl font-extrabold">{titulo}</p>}{children}</div>
    </div>
  );
}

export function Logo({ className = 'text-3xl' }) {
  return <p className={`font-logo leading-none ${className}`}>Fast Check-In</p>;
}

export function BotaoAjuda({ aoClicar, className = '' }) {
  return (
    <button type="button" onClick={aoClicar} className={`flex items-center gap-2 rounded-full bg-ouro px-5 py-3 font-titulo text-xl font-extrabold text-vinho-escuro shadow-cartao active:bg-ouro-claro ${className}`}>
      <Icone nome="sino" className="h-7 w-7" /><span className="hidden sm:inline">Preciso de ajuda</span><span className="sm:hidden">Ajuda</span>
    </button>
  );
}

/* Barra do topo: marca, passos do check-in e ajuda. Em tela pequena os passos viram uma barra de progresso. */
export function Topo({ passos, atual, aoAjuda }) {
  const n = passos.length;
  return (
    <header className="padrao-topo shrink-0 bg-vinho text-creme">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3 sm:px-8 xl:flex-nowrap">
        <Logo className="text-2xl sm:text-3xl" />
        <BotaoAjuda aoClicar={aoAjuda} className="order-2 ml-auto xl:order-3" />
        <nav aria-label="Passos do check-in" className="order-3 w-full xl:order-2 xl:w-auto xl:flex-1">
          {/* Telas grandes: círculos numerados com o nome de cada passo */}
          <ol className="mx-auto hidden max-w-3xl xl:grid" style={{ gridTemplateColumns: `repeat(${n}, minmax(0, 1fr))` }}>
            {passos.map(([id, nome], i) => (
              <li key={id} aria-current={i === atual ? 'step' : undefined} className="relative flex flex-col items-center gap-1">
                {/* linha que liga o centro deste círculo ao do próximo */}
                {i < n - 1 && <span aria-hidden="true" className={`absolute left-1/2 top-[1.125rem] h-0.5 w-full -translate-y-1/2 ${i < atual ? 'bg-creme' : 'bg-creme/25'}`} />}
                <span className={`relative flex h-9 w-9 items-center justify-center rounded-full border-2 font-titulo text-lg font-extrabold ${i === atual ? 'border-ouro bg-ouro text-vinho-escuro' : i < atual ? 'border-creme bg-creme text-vinho' : 'border-creme/40 bg-vinho text-creme/50'}`}>
                  {i < atual ? <Svg nome="check" className="h-5 w-5" /> : i + 1}
                </span>
                <span className={`text-base font-bold leading-none ${i === atual ? 'text-ouro-claro' : i < atual ? 'text-creme' : 'text-creme/50'}`}>{nome}</span>
              </li>
            ))}
          </ol>
          {/* Telas pequenas: barra de progresso e o nome do passo */}
          <div className="xl:hidden">
            <div className="flex gap-1.5" aria-hidden="true">
              {passos.map(([id], i) => <span key={id} className={`h-2 flex-1 rounded-full ${i < atual ? 'bg-creme' : i === atual ? 'bg-ouro' : 'bg-creme/25'}`} />)}
            </div>
            <p className="mt-1.5 text-base font-bold text-ouro-claro">Passo {Math.min(atual + 1, n)} de {n} · {passos[Math.min(atual, n - 1)]?.[1]}</p>
          </div>
        </nav>
      </div>
      <div className="h-1 bg-ouro" />
    </header>
  );
}

/*
 * Uma tela do totem: título, conteúdo e uma barra de botões sempre visível na parte de baixo
 * (os botões nunca ficam para fora da tela). cheio = o conteúdo ocupa toda a altura (telas de câmera).
 */
export function Tela({ icone, titulo, subtitulo, voltar, acoes, aviso, cheio = false, children }) {
  return (
    <div className="tela-entra flex h-full min-h-0 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className={`mx-auto flex w-full max-w-5xl flex-col items-center gap-4 px-5 py-5 sm:px-8 ${cheio ? 'h-full min-h-[22rem]' : 'min-h-full justify-center gap-5 py-6'}`}>
          {titulo && (
            <header className="flex flex-col items-center gap-2 text-center">
              {icone && <span className="text-vinho [@media(max-height:820px)]:hidden">{icone}</span>}
              <h1 className={`font-titulo font-extrabold leading-tight text-vinho-escuro ${cheio ? 'text-2xl sm:text-4xl' : 'text-3xl sm:text-5xl'}`}>{titulo}</h1>
              {subtitulo && <p className={`max-w-3xl leading-snug text-tinta/80 ${cheio ? 'text-xl' : 'text-2xl'}`}>{subtitulo}</p>}
            </header>
          )}
          {children}
        </div>
      </div>
      {(acoes || voltar) && (
        <footer className="shrink-0 border-t border-vinho/10 bg-white px-5 py-4 shadow-[0_-8px_24px_rgba(42,28,32,0.06)] sm:px-8">
          {aviso && <div className="mx-auto mb-3 max-w-6xl">{aviso}</div>}
          {/* Tela grande: Voltar e opções à esquerda, a ação principal (colorida) à direita; se faltar largura, a principal desce para a linha de baixo.
              Celular: duas colunas, com a ação principal ocupando a linha de baixo inteira. */}
          <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-3 max-sm:grid max-sm:grid-cols-2 max-sm:gap-2 sm:[&_[data-principal]]:ml-auto max-sm:[&_[data-principal]]:order-last max-sm:[&_[data-principal]]:col-span-2">
            {voltar && <Botao cor="claro" onClick={voltar}><Svg nome="voltar" className="h-8 w-8" />Voltar</Botao>}
            {acoes}
          </div>
        </footer>
      )}
    </div>
  );
}

/* Maior caixa com a proporção do vídeo que cabe no espaço disponível: a câmera nunca estoura a tela.
   `reservaRem` é a altura que os textos embaixo do vídeo ocupam (ficam juntos do vídeo, no meio da área). */
export function useCaber(aspecto, reservaRem = 0) {
  const ref = useRef(null);
  const [t, setT] = useState({ w: 0, h: 0 });
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const medir = () => {
      const { width, height: total } = el.getBoundingClientRect();
      const height = total - reservaRem * (parseFloat(getComputedStyle(document.documentElement).fontSize) || 16);
      if (!width || height < 80) return;
      const w = Math.min(width, height * aspecto);
      setT({ w: Math.floor(w), h: Math.floor(w / aspecto) });
    };
    medir();
    const ro = new ResizeObserver(medir);
    ro.observe(el);
    return () => ro.disconnect();
  }, [aspecto, reservaRem]);
  return [ref, t];
}

/* Janela por cima da tela (ajuda, aviso de inatividade, escolha de câmera, foto ampliada). */
export function Janela({ rotulo, aoFechar, escura = false, largo = false, children }) {
  return (
    <div role="dialog" aria-modal="true" aria-label={rotulo} onClick={aoFechar} className={`fixed inset-0 z-30 flex items-end justify-center p-4 sm:items-center sm:p-6 ${escura ? 'bg-black/90' : 'bg-vinho-escuro/80'}`}>
      <div onClick={(e) => e.stopPropagation()} className={`max-h-full w-full overflow-y-auto ${largo ? 'max-w-5xl' : 'max-w-2xl'}`}>{children}</div>
    </div>
  );
}
