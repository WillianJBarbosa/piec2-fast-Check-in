import { abrirCamera, proxima, lembrada, lembrar, ehVirtual, nomeAmigavel, nota, ordenarCameras, temRotulos, explicarErro } from './src/camera.js';
let falhas = 0; const ok = (c, m) => { console.log((c ? 'OK  ' : 'FALHOU ') + m); if (!c) falhas++; };
const erro = (name) => Object.assign(new Error(name), { name });
const simular = (regra) => { const pedidos = []; Object.defineProperty(globalThis, 'navigator', { configurable: true, value: { mediaDevices: { getUserMedia: async ({ video }) => { pedidos.push(video); const e = regra(video); if (e) throw e; return { id: 'stream' }; } } } }); return pedidos; };

let p = simular(() => null);
await abrirCamera({ preferida: 'abc' });
ok(p.length === 1 && p[0].deviceId.exact === 'abc', 'usa a câmera escolhida na primeira tentativa');

p = simular((v) => (v.deviceId || v.width ? erro('OverconstrainedError') : null)); // câmera virtual só aceita pedido simples
const s = await abrirCamera({ preferida: 'abc' });
ok(s.id === 'stream' && p.length === 4 && p[3] === true, 'recua até "qualquer câmera" quando a virtual recusa as exigências (' + p.length + ' tentativas)');

p = simular(() => erro('NotAllowedError'));
let negou = false; try { await abrirCamera({}); } catch (e) { negou = e.name === 'NotAllowedError'; }
ok(negou && p.length === 1, 'permissão negada não insiste');

p = simular((v) => (v === true ? null : erro('NotFoundError')));
ok((await abrirCamera({ facing: 'user' })).id === 'stream' && p.at(-1) === true, 'câmera "facingMode" inexistente cai para qualquer câmera');

const cams = [{ deviceId: 'a' }, { deviceId: 'b' }, { deviceId: 'c' }];
ok(proxima(cams, 'a') === 'b' && proxima(cams, 'c') === 'a' && proxima(cams, 'zzz') === 'a' && proxima([cams[0]], 'a') === 'a', 'trocar câmera percorre a lista e volta ao início');

globalThis.localStorage = { _d: {}, getItem(k) { return this._d[k] ?? null; }, setItem(k, v) { this._d[k] = v; }, removeItem(k) { delete this._d[k]; } };
lembrar('k', 'x'); ok(lembrada('k') === 'x', 'lembra a câmera escolhida'); lembrar('k', ''); ok(lembrada('k') === '', 'esquece quando vazio');
globalThis.localStorage = { getItem() { throw new Error('bloqueado'); }, setItem() { throw new Error('bloqueado'); }, removeItem() { throw new Error('bloqueado'); } };
ok(lembrada('k') === '' && (lembrar('k', 'x'), true), 'sem armazenamento não quebra');

// ---- Câmeras virtuais (o erro do DroidCam): o navegador abria a "padrão", que no Windows costuma ser a virtual.
for (const nome of ['DroidCam Source 3', 'OBS Virtual Camera', 'Iriun Webcam', 'Camo', 'ManyCam Virtual Webcam', 'EpocCam Camera', 'NVIDIA Broadcast', 'Snap Camera', 'XSplit VCam']) ok(ehVirtual(nome), `${nome} é virtual`);
for (const nome of ['Integrated Webcam (04f2:b6b6)', 'HD Webcam C920', 'USB2.0 HD UVC WebCam', 'Logitech BRIO', 'FaceTime HD Camera', 'Câmera frontal']) ok(!ehVirtual(nome), `${nome} NÃO é virtual`);
ok(nomeAmigavel('Integrated Webcam (04f2:b6b6)') === 'Integrated Webcam' && nomeAmigavel('') === 'Câmera sem nome' && nomeAmigavel('DroidCam Source 3') === 'DroidCam Source 3', 'tira o código (vid:pid) do nome');

const lista = [{ deviceId: 'd', label: 'DroidCam Source 3' }, { deviceId: 'o', label: 'OBS Virtual Camera' }, { deviceId: 'w', label: 'Integrated Webcam (04f2:b6b6)' }];
ok(ordenarCameras(lista, 'documento')[0].deviceId === 'w', 'webcam de verdade fica na frente do DroidCam (documento)');
ok(ordenarCameras(lista, 'rosto')[0].deviceId === 'w', 'webcam de verdade fica na frente do DroidCam (rosto)');
ok(ordenarCameras(lista, 'documento').slice(1).map((c) => c.deviceId).join() === 'd,o', 'virtuais ficam por último, na ordem original');
const duas = [{ deviceId: 'v', label: 'DroidCam Source 3' }, { deviceId: 't', label: 'Câmera traseira' }, { deviceId: 'f', label: 'Câmera frontal' }];
ok(ordenarCameras(duas, 'documento')[0].deviceId === 't' && ordenarCameras(duas, 'rosto')[0].deviceId === 'f', 'traseira para o documento, frontal para o rosto');
ok(ordenarCameras([lista[0]], 'documento')[0].deviceId === 'd', 'se só existe a virtual, ela ainda é usada');
ok(nota(lista[2], 'rosto') < nota(lista[0], 'rosto'), 'nota da real é menor (melhor) que a da virtual');
ok(!temRotulos([{ deviceId: '', label: '' }]) && temRotulos(lista), 'nomes só aparecem depois da permissão');

// ---- A escolha exata nunca cai para a câmera padrão (que poderia ser a virtual)
p = simular((v) => (v.deviceId ? erro('NotReadableError') : null));
let recusou = false; try { await abrirCamera({ preferida: 'w', exato: true }); } catch (e) { recusou = e.name === 'NotReadableError'; }
ok(recusou && p.every((v) => v.deviceId), 'com exato=true, se a câmera falha não tenta a padrão (' + p.length + ' tentativas, todas com deviceId)');

// ---- Mensagens para o hóspede
const dizem = (nome, cod) => ok(explicarErro({ name: nome }, true).codigo === cod, `${nome} -> ${cod}`);
dizem('NotAllowedError', 'negada'); dizem('NotFoundError', 'ausente'); dizem('NotReadableError', 'ocupada'); dizem('OverconstrainedError', 'recusou'); dizem('Qualquer', 'desconhecido');
ok(explicarErro({ name: 'NotAllowedError' }, false).codigo === 'inseguro', 'endereço sem https/localhost explica o motivo');
ok(Object.values({ a: explicarErro({ name: 'NotReadableError' }, true) }).every((e) => e.titulo && e.texto && /Tentar de novo/.test(e.texto)), 'toda mensagem diz o que fazer');

process.exit(falhas ? 1 : 0);
