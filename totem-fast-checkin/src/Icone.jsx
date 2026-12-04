// Ícones do totem, todos em SVG de traço (herdam a cor do texto e ficam nítidos em qualquer tamanho).
// Os PNGs antigos de public/icons vinham com fundo preenchido (camera, chaves, engrenagem, predio) e apareciam
// como quadrados sólidos; por isso foram redesenhados aqui. Para trocar um ícone, edite o desenho em D.
const D = {
  // peças do fluxo
  predio: <><path d="M4 21V5.5A1.5 1.5 0 0 1 5.5 4h8A1.5 1.5 0 0 1 15 5.5V21" /><path d="M15 9.5h3.5A1.5 1.5 0 0 1 20 11v10" /><path d="M2 21h20" /><path d="M8 8h2M8 12h2M8 16h2" /><path d="M17.5 13.5v.01M17.5 17v.01" /></>,
  camera: <><path d="M4 8h3l1.5-2.5h7L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z" /><circle cx="12" cy="13" r="3.8" /></>,
  chaves: <><circle cx="8" cy="15.5" r="4" /><path d="M10.9 12.6L20 3.5" /><path d="M16.5 7l3 3" /><path d="M14 9.5l2 2" /></>,
  documento: <><rect x="2.5" y="5" width="19" height="14" rx="2.5" /><circle cx="8.5" cy="11" r="2" /><path d="M5.5 16c.6-1.6 1.8-2.4 3-2.4s2.4.8 3 2.4" /><path d="M14 10h5M14 14h4" /></>,
  pessoa: <><circle cx="12" cy="8" r="4" /><path d="M4 21c.8-4 4-6 8-6s7.2 2 8 6" /></>,
  sino: <><path d="M5 17a7 7 0 0 1 14 0" /><path d="M3 17h18" /><path d="M2 21h20" /><path d="M12 7V4.5M10 4.5h4" /></>,
  engrenagem: <path d="M12 3a9 9 0 1 0 9 9" />,
  // ações e avisos
  cadeado: <><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></>,
  check: <path d="M4 12.5l5 5L20 6.5" />,
  refazer: <><path d="M20 12a8 8 0 1 1-2.6-5.9" /><path d="M20 4v5h-5" /></>,
  alerta: <><path d="M12 3l10 18H2L12 3z" /><path d="M12 10v5M12 18v.5" /></>,
  voltar: <><path d="M19 12H5" /><path d="M11 6l-6 6 6 6" /></>,
  seta: <><path d="M5 12h14" /><path d="M13 6l6 6-6 6" /></>,
  fechar: <path d="M6 6l12 12M18 6L6 18" />,
  mais: <path d="M12 5v14M5 12h14" />,
  menos: <path d="M5 12h14" />,
  trocar: <><path d="M4 8h13" /><path d="M13 4l4 4-4 4" /><path d="M20 16H7" /><path d="M11 12l-4 4 4 4" /></>,
  relogio: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
  virtual: <><rect x="3" y="5" width="18" height="12" rx="2" /><path d="M8 21h8M12 17v4" /></>,
};

export function Svg({ nome, className = 'h-16 w-16', traco = 2 }) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={traco} strokeLinecap="round" strokeLinejoin="round" className={className}>{D[nome]}</svg>;
}

// Mesmo desenho; nos ícones grandes o traço é mais fino para não pesar.
export function Icone({ nome, className = 'h-16 w-16' }) {
  return <Svg nome={nome} className={className} traco={/\bh-(1[6-9]|[2-9]\d)\b/.test(className) ? 1.5 : 2} />;
}
