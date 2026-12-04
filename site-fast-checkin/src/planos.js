import { planos } from './content.js';

const moeda = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });

export const formatarMoeda = (valor) => moeda.format(valor);

export const achar = (id) => planos.lista.find((p) => p.id === id);

// valor por mês equivalente
export const valorPorMes = (plano) => plano.valor / plano.meses;

// economia (%) em relação a pagar mês a mês
export function economia(plano) {
  const mensal = planos.lista.find((p) => p.meses === 1);
  if (!mensal || plano.meses === 1) return 0;
  return Math.round((1 - plano.valor / (mensal.valor * plano.meses)) * 100);
}
