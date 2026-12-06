import { useState } from 'react';
import * as I from './icons.jsx';

/* ---------- peças de interface do painel ---------- */
export const campo = 'w-full rounded-lg border border-ardosia/25 bg-white px-3 py-2.5 text-sm text-tinta outline-none transition placeholder:text-ardosia/50 focus:border-ouro focus:ring-4 focus:ring-ouro/25';
export const cartao = 'rounded-2xl bg-white p-6 shadow-cartao ring-1 ring-ardosia/10';

const BOTOES = {
  principal: 'bg-ardosia text-white hover:bg-ardosia-escuro',
  ouro: 'bg-ouro text-ardosia-escuro hover:bg-ouro-claro',
  claro: 'border border-ardosia/25 bg-white text-ardosia hover:bg-ardosia-claro',
  perigo: 'border border-red-200 bg-white text-red-700 hover:bg-red-50',
};
const TAMANHOS = { m: 'px-3.5 py-2 text-sm', p: 'px-3 py-1.5 text-[13px]' }; // p = pequeno, para as linhas das tabelas
export const Botao = ({ cor = 'principal', tam = 'm', className = '', ...p }) => (
  <button
    {...p}
    className={`inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-lg font-semibold ${TAMANHOS[tam]} transition focus:outline-none focus-visible:ring-4 focus-visible:ring-ouro/40 disabled:cursor-not-allowed disabled:opacity-60 ${BOTOES[cor]} ${className}`}
  />
);

export const Rotulo = ({ t, children }) => <label className="grid gap-1.5 text-sm font-medium text-ardosia-escuro">{t}{children}</label>;

const TONS = {
  verde: ['bg-emerald-50 text-emerald-800 ring-emerald-600/20', 'bg-emerald-500'],
  ambar: ['bg-amber-50 text-amber-800 ring-amber-600/25', 'bg-amber-500'],
  vermelho: ['bg-red-50 text-red-800 ring-red-600/20', 'bg-red-500'],
  ouro: ['bg-ouro/15 text-ouro-escuro ring-ouro/40', 'bg-ouro'],
  cinza: ['bg-ardosia-claro text-ardosia ring-ardosia/15', 'bg-ardosia/60'],
};
export const Selo = ({ tom = 'cinza', children }) => (
  <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${TONS[tom][0]}`}>
    <span className={`h-1.5 w-1.5 rounded-full ${TONS[tom][1]}`} />
    {children}
  </span>
);

export const Estado = ({ s }) => <Selo tom={s === 'CONFIRMED' ? 'verde' : 'ambar'}>{{ CONFIRMED: 'Confirmada', PENDING: 'Pendente' }[s] ?? s}</Selo>;
export const situacao = (f) => (f.status === 'PENDING' && f.reviewRequired ? <Selo tom="vermelho">Revisar</Selo> : <Estado s={f.status} />);

export const ROSTO = {
  COMPATIVEL: ['Compatível', 'verde'],
  REVISAR: ['Revisar', 'ambar'],
  DIFERENTE: ['Diferente', 'vermelho'],
};
export const Rosto = ({ f }) => {
  if (!f.facialResult) {
    // Sem resultado: o hóspede não aceitou a biometria, ou a comparação não terminou (serviço facial desligado ou ocupado).
    // Nos dois casos quem confere o rosto é a recepção, pessoalmente.
    return f.status === 'PENDING'
      ? <span className="text-xs font-medium text-ardosia">Sem comparação: conferir pessoalmente</span>
      : <span className="text-xs text-ardosia/70">Não verificado</span>;
  }
  const [nome, tom] = ROSTO[f.facialResult] ?? [f.facialResult, 'cinza'];
  return (
    <span className="grid gap-1">
      <Selo tom={tom}>{nome}</Selo>
      {f.facialConfirmedManually && <span className="text-xs text-ardosia/70">conferido pela recepção</span>}
    </span>
  );
};

export const Titulo = ({ t, sub, icone: Icone }) => (
  <header className="mb-6 flex items-start gap-4">
    {Icone && (
      <span className="mt-0.5 hidden h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-ardosia text-ouro-claro sm:flex">
        <Icone className="h-6 w-6" />
      </span>
    )}
    <div>
      <h1 className="font-titulo text-2xl font-extrabold text-ardosia-escuro">{t}</h1>
      {sub && <p className="mt-1 text-sm text-ardosia/80">{sub}</p>}
    </div>
  </header>
);

export const Tabela = ({ cols, linhas, vazio }) => (
  <div className="overflow-x-auto rounded-2xl bg-white shadow-cartao ring-1 ring-ardosia/10">
    <table className="w-full text-left text-sm">
      <thead className="bg-ardosia-claro/70 text-xs uppercase tracking-wide text-ardosia">
        <tr>{cols.map((c, i) => <th key={i} className="px-4 py-3 font-bold">{c}</th>)}</tr>
      </thead>
      <tbody>
        {linhas.length === 0 && (
          <tr>
            <td colSpan={cols.length} className="px-4 py-10 text-center text-ardosia/70">
              <I.Vazio className="mx-auto mb-2 h-8 w-8 text-ardosia/40" />
              {vazio}
            </td>
          </tr>
        )}
        {linhas.map((l, i) => (
          <tr key={i} className="border-t border-ardosia/10 transition-colors hover:bg-ardosia-claro/40">
            {l.map((c, j) => <td key={j} className="px-4 py-3 align-middle">{c}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

export const Erro = ({ m }) =>
  m ? (
    <p role="alert" className="mb-3 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
      <I.Alerta className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{m}</span>
    </p>
  ) : null;

/* roda uma ação na API, mostra o erro e recarrega os dados */
export function useAcao(recarregar) {
  const [erro, setErro] = useState('');
  const [ocupado, setOcupado] = useState(false);
  const rodar = async (fn) => {
    setOcupado(true); setErro('');
    try { await fn(); await recarregar(); return true; }
    catch (e) { setErro(e.message); return false; }
    finally { setOcupado(false); }
  };
  return { erro, ocupado, rodar };
}
