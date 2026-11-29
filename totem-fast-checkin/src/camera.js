// Abertura da câmera com alternativas, escolha de câmera e lembrança da escolha neste navegador.
// Câmeras virtuais (DroidCam, Iriun, OBS) costumam recusar resoluções e "facingMode": por isso cada
// tentativa pede menos que a anterior, até pedir só "qualquer câmera".

export const lembrada = (chave) => { try { return localStorage.getItem(chave) || ''; } catch { return ''; } };
export const lembrar = (chave, id) => { try { id ? localStorage.setItem(chave, id) : localStorage.removeItem(chave); } catch { /* sem armazenamento: tudo bem */ } };

export async function listarCameras() {
  try { return (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'videoinput'); } catch { return []; }
}

export async function abrirCamera({ preferida = '', facing = 'environment', largura = 1920, altura = 1080 } = {}) {
  const tentativas = [];
  if (preferida) tentativas.push({ deviceId: { exact: preferida }, width: { ideal: largura }, height: { ideal: altura } }, { deviceId: { exact: preferida } });
  tentativas.push({ facingMode: facing, width: { ideal: largura }, height: { ideal: altura } }, true);
  let ultimo;
  for (const video of tentativas) {
    try { return await navigator.mediaDevices.getUserMedia({ video }); } catch (e) {
      ultimo = e;
      if (e?.name === 'NotAllowedError' || e?.name === 'SecurityError') throw e; // permissão negada: insistir não adianta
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
