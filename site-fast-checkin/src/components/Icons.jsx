// Ícones em SVG (sem arquivos de imagem). Os grandes usam traço fino, como no modelo.
const base = { fill: 'none', stroke: 'currentColor', strokeLinecap: 'round', strokeLinejoin: 'round' };

export function Seta({ className = 'h-4 w-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...base} strokeWidth="2" aria-hidden="true">
      <path d="M4 12h16M14 6l6 6-6 6" />
    </svg>
  );
}
export function Check({ className = 'h-5 w-5' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...base} strokeWidth="2.5" aria-hidden="true">
      <path d="m5 12.5 4.5 4.5L19 7.5" />
    </svg>
  );
}
export function Menu({ className = 'h-7 w-7' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...base} strokeWidth="2" aria-hidden="true">
      <path d="M4 7h16M4 12h16M4 17h16" />
    </svg>
  );
}
export function Fechar({ className = 'h-7 w-7' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...base} strokeWidth="2" aria-hidden="true">
      <path d="M6 6l12 12M18 6 6 18" />
    </svg>
  );
}

// Ícones grandes dos serviços
function Grande({ children }) {
  return (
    <svg viewBox="0 0 64 64" className="h-20 w-20 text-neutral-700" {...base} strokeWidth="2" aria-hidden="true">
      {children}
    </svg>
  );
}
export function Predio() {
  return (
    <Grande>
      <path d="M8 58V14h20v44M16 14V8h4v6M28 24h14v34M8 58h34" />
      <path d="M13 22h10M13 29h10M13 36h10M13 43h10M13 50h10M33 31h4M33 38h4M33 45h4M33 52h4" />
      <circle cx="49" cy="14" r="5" />
      <path d="M49 4v3M49 21v3M39 14h3M56 14h3M42 7l2 2M54 19l2 2M56 7l-2 2M44 19l-2 2" />
    </Grande>
  );
}
export function Cadeado() {
  return (
    <Grande>
      <path d="M20 28V18a12 12 0 0 1 24 0M44 28v-3" />
      <rect x="12" y="28" width="40" height="30" rx="6" />
      <circle cx="32" cy="41" r="4" />
      <path d="M32 45v6" />
    </Grande>
  );
}
export function Ficha() {
  return (
    <Grande>
      <path d="M8 50V12h38v8M8 50a5 5 0 0 0 5 5h40a3 3 0 0 0 3-3V26H46" />
      <path d="M46 20v32a3 3 0 0 0 3 3" />
      <rect x="14" y="18" width="14" height="10" />
      <path d="M14 36h26M14 43h26M33 22h9" />
      <path d="m50 8 6 6-12 12-7 1 1-7z" />
    </Grande>
  );
}
export const iconesServico = { predio: Predio, cadeado: Cadeado, ficha: Ficha };
