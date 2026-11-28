// Funções de imagem e de formatação. Tudo roda no navegador e nada é guardado.

const LARGURA_JUNTA = 1600;
const LIMITE_BYTES = 6 * 1024 * 1024; // a API aceita até 8 MB; fica uma folga

function paraBlob(canvas, qualidade) {
  return new Promise((ok, falha) => canvas.toBlob((b) => (b ? ok(b) : falha(new Error('Não foi possível preparar a imagem.'))), 'image/jpeg', qualidade));
}

// Junta frente e verso numa única imagem (frente em cima, verso embaixo), para o OCR ler os dois lados
// de uma vez, sem mudar a API. A comparação do rosto usa só a frente.
export async function juntarFrenteEVerso(frente, verso) {
  const [a, b] = await Promise.all([createImageBitmap(frente), createImageBitmap(verso)]);
  const ha = Math.round((a.height * LARGURA_JUNTA) / a.width);
  const hb = Math.round((b.height * LARGURA_JUNTA) / b.width);
  const c = document.createElement('canvas');
  c.width = LARGURA_JUNTA; c.height = ha + hb;
  const g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height);
  g.drawImage(a, 0, 0, LARGURA_JUNTA, ha);
  g.drawImage(b, 0, ha, LARGURA_JUNTA, hb);
  a.close(); b.close();
  let blob = await paraBlob(c, 0.9);
  if (blob.size > LIMITE_BYTES) blob = await paraBlob(c, 0.75);
  return blob;
}

export const soDigitos = (t) => String(t ?? '').replace(/\D/g, '');

export function formatarCpf(t) {
  const d = soDigitos(t).slice(0, 11);
  return d.replace(/^(\d{3})(\d)/, '$1.$2').replace(/^(\d{3})\.(\d{3})(\d)/, '$1.$2.$3').replace(/\.(\d{3})(\d)/, '.$1-$2');
}

export function formatarData(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '');
  return m ? `${m[3]}/${m[2]}/${m[1]}` : '';
}

export function idade(iso, hoje = new Date()) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '');
  if (!m) return null;
  let n = hoje.getFullYear() - Number(m[1]);
  if (hoje.getMonth() + 1 < Number(m[2]) || (hoje.getMonth() + 1 === Number(m[2]) && hoje.getDate() < Number(m[3]))) n--;
  return n >= 0 && n < 130 ? n : null;
}
