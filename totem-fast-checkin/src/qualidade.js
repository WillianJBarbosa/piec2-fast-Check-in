// Medidas simples de qualidade da imagem, feitas no próprio navegador (nada é enviado).
// Os limites foram calibrados com documentos fictícios; se a captura automática disparar cedo
// demais ou nunca disparar na sua câmera, ajuste só os números abaixo. O botão manual sempre existe.
export const PROPORCAO_DOCUMENTO = 85.6 / 54; // cartão de documento (RG, CNH): 85,6 x 54 mm

export const LIMITES = {
  brilhoMin: 70,       // abaixo disso: pouca luz
  brilhoMax: 225,      // acima disso: luz demais ou reflexo
  nitidezMin: 150,     // variância do Laplaciano (imagem de 320 px de largura): abaixo, está sem foco
  movimentoMax: 4,     // diferença média entre quadros (0 a 255): acima, está se mexendo
  amostrasParaCapturar: 6, // quadros bons seguidos (a cada 250 ms) antes de fotografar sozinho
};

// Retângulo da moldura dentro do vídeo, em pixels do vídeo. A tela e o recorte usam esta mesma conta.
export function moldura(larguraVideo, alturaVideo, proporcao = PROPORCAO_DOCUMENTO) {
  const w = Math.min(larguraVideo * 0.82, alturaVideo * 0.9 * proporcao);
  const h = w / proporcao;
  return { x: (larguraVideo - w) / 2, y: (alturaVideo - h) / 2, w, h };
}

// rgba: Uint8ClampedArray (ImageData.data) de uma imagem w x h.
export function analisar(rgba, w, h) {
  const cinza = new Uint8ClampedArray(w * h);
  let soma = 0;
  for (let i = 0, p = 0; i < cinza.length; i++, p += 4) {
    const g = 0.299 * rgba[p] + 0.587 * rgba[p + 1] + 0.114 * rgba[p + 2];
    cinza[i] = g;
    soma += g;
  }
  let s = 0, s2 = 0, n = 0;
  for (let y = 1; y < h - 1; y++) {
    for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      const l = cinza[i - 1] + cinza[i + 1] + cinza[i - w] + cinza[i + w] - 4 * cinza[i];
      s += l; s2 += l * l; n++;
    }
  }
  const media = s / n;
  return { cinza, brilho: soma / (w * h), nitidez: s2 / n - media * media };
}

// Diferença média entre dois quadros em cinza (mesmo tamanho).
export function movimento(a, b) {
  if (!a || !b || a.length !== b.length) return Infinity;
  let d = 0;
  for (let i = 0; i < a.length; i++) d += Math.abs(a[i] - b[i]);
  return d / a.length;
}

// Junta as medidas num diagnóstico simples para a tela.
export function avaliar(analise, anterior) {
  const { brilho, nitidez, cinza } = analise;
  const luz = brilho >= LIMITES.brilhoMin && brilho <= LIMITES.brilhoMax;
  const foco = nitidez >= LIMITES.nitidezMin;
  const firme = movimento(cinza, anterior) <= LIMITES.movimentoMax;
  return { luz, foco, firme, pouca: brilho < LIMITES.brilhoMin, muita: brilho > LIMITES.brilhoMax, pronto: luz && foco && firme };
}
