// Escolha e abertura da câmera. Só lógica, sem React (por isso dá para testar com `npm run teste:camera`).
//
// Por que existe: sem dizer qual câmera, o navegador abre a "padrão" do Windows, e programas como o DroidCam,
// Iriun ou OBS instalam uma câmera virtual que costuma ficar em primeiro lugar. O resultado é a tela preta
// com "Start DroidCam" no lugar da imagem. Aqui as câmeras virtuais ficam por último, a menos que a pessoa as escolha.

export const lembrada = (chave) => { try { return localStorage.getItem(chave) || ''; } catch { return ''; } };
export const lembrar = (chave, id) => { try { id ? localStorage.setItem(chave, id) : localStorage.removeItem(chave); } catch { /* sem armazenamento: tudo bem */ } };
export const chaveDe = (papel) => `totem.camera.${papel}`;

// Câmeras de programas (celular como webcam, mesa de corte...), não de hardware.
const VIRTUAIS = /droidcam|iriun|\bobs\b|virtual|\bcamo\b|ivcam|epoccam|manycam|xsplit|snap camera|splitcam|vcam|mmhmm|nvidia broadcast|streamlabs|newtek|\bndi\b/i;
export const ehVirtual = (rotulo = '') => VIRTUAIS.test(rotulo);

// "Integrated Webcam (13d3:5666)" -> "Integrated Webcam"
export const nomeAmigavel = (rotulo = '') => rotulo.replace(/\s*\([0-9a-f]{4}:[0-9a-f]{4}\)\s*$/i, '').trim() || 'Câmera sem nome';

// Palavras que indicam a câmera certa para cada uso (a traseira para o documento, a frontal para o rosto).
const DICAS = { documento: /back|rear|traseira|environment|document/i, rosto: /front|frontal|user|integrated|webcam|hd camera|facetime/i };

// Quanto menor a nota, melhor a câmera. Virtual pesa muito mais que qualquer dica.
export function nota(camera, papel = 'documento', posicao = 0) {
  return (ehVirtual(camera.label) ? 100 : 0) + (DICAS[papel]?.test(camera.label) ? 0 : 10) + posicao * 0.01;
}

export function ordenarCameras(cameras, papel = 'documento') {
  return cameras
    .map((c, i) => ({ c, n: nota(c, papel, i) }))
    .sort((a, b) => a.n - b.n)
    .map((x) => x.c);
}

// Só depois da primeira permissão o navegador revela os nomes das câmeras.
export const temRotulos = (cameras) => cameras.some((c) => c.label);

export async function listarCameras() {
  try { return (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'videoinput'); } catch { return []; }
}

export const idDaFaixa = (stream) => stream?.getVideoTracks?.()[0]?.getSettings?.().deviceId || '';
export const rotuloDaFaixa = (stream) => stream?.getVideoTracks?.()[0]?.label || '';
export const permissaoNegada = (e) => e?.name === 'NotAllowedError' || e?.name === 'SecurityError';

// Câmeras virtuais costumam recusar resolução e "facingMode": cada tentativa pede menos que a anterior,
// até pedir só "qualquer câmera". Com `exato`, nunca cai para a câmera padrão (para a escolha ser respeitada).
export async function abrirCamera({ preferida = '', facing = 'environment', largura = 1920, altura = 1080, exato = false } = {}) {
  const tentativas = [];
  if (preferida) tentativas.push({ deviceId: { exact: preferida }, width: { ideal: largura }, height: { ideal: altura } }, { deviceId: { exact: preferida } });
  if (!exato || !preferida) tentativas.push({ facingMode: facing, width: { ideal: largura }, height: { ideal: altura } }, true);
  let ultimo;
  for (const video of tentativas) {
    try { return await navigator.mediaDevices.getUserMedia({ video }); } catch (e) {
      ultimo = e;
      if (permissaoNegada(e)) throw e; // permissão negada: insistir não adianta
    }
  }
  throw ultimo;
}

// Próxima câmera da lista, depois da atual.
export function proxima(cameras, atualId) {
  if (cameras.length < 2) return cameras[0]?.deviceId ?? '';
  const i = cameras.findIndex((c) => c.deviceId === atualId);
  return cameras[(i + 1) % cameras.length].deviceId;
}

// Texto para o hóspede (e para a recepção) quando a câmera não abre: diz o que fazer, não só que falhou.
export function explicarErro(e, seguro = typeof isSecureContext === 'undefined' ? true : isSecureContext) {
  if (!seguro) return { codigo: 'inseguro', titulo: 'A câmera só funciona em endereço seguro', texto: 'Abra o totem por http://localhost:5174 (ou por https). Endereços como 192.168… não liberam a câmera.' };
  switch (e?.name) {
    case 'NotAllowedError': case 'SecurityError':
      return { codigo: 'negada', titulo: 'Falta liberar a câmera', texto: 'Toque no cadeado ao lado do endereço, escolha "Permitir" para a câmera e toque em Tentar de novo.' };
    case 'NotFoundError': case 'DevicesNotFoundError':
      return { codigo: 'ausente', titulo: 'Nenhuma câmera encontrada', texto: 'Conecte uma câmera e toque em Tentar de novo. Se o aviso continuar, procure a recepção.' };
    case 'NotReadableError': case 'TrackStartError': case 'AbortError':
      return { codigo: 'ocupada', titulo: 'A câmera está ocupada', texto: 'Feche os programas que usam a câmera (Zoom, Teams, DroidCam Client, outra aba) e toque em Tentar de novo.' };
    case 'OverconstrainedError': case 'ConstraintNotSatisfiedError':
      return { codigo: 'recusou', titulo: 'Esta câmera não aceitou o pedido', texto: 'Toque em Tentar de novo ou escolha outra câmera.' };
    default:
      return { codigo: 'desconhecido', titulo: 'Não foi possível abrir a câmera', texto: 'Toque em Tentar de novo. Se não resolver, procure a recepção.' };
  }
}
