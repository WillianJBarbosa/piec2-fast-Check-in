// Ícones enviados (PNG usado como máscara, para herdar a cor do texto).
export function Icone({ nome, className = 'h-16 w-16' }) {
  const url = `url(/icons/${nome}.png)`;
  return <span aria-hidden="true" className={`inline-block bg-current ${className}`}
    style={{ WebkitMaskImage: url, maskImage: url, WebkitMaskSize: 'contain', maskSize: 'contain', WebkitMaskRepeat: 'no-repeat', maskRepeat: 'no-repeat', WebkitMaskPosition: 'center', maskPosition: 'center' }} />;
}

// Ícones que faltaram na lista: desenhados aqui, simples. Troque por PNG se quiser.
const D = {
  cadeado: <><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></>,
  check: <path d="M4 12.5l5 5L20 6.5" />,
  refazer: <><path d="M20 12a8 8 0 1 1-2.6-5.9" /><path d="M20 4v5h-5" /></>,
  alerta: <><path d="M12 3l10 18H2L12 3z" /><path d="M12 10v5M12 18v.5" /></>,
};
export function Svg({ nome, className = 'h-16 w-16' }) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>{D[nome]}</svg>;
}
