import { abrirCamera, proxima, lembrada, lembrar } from './src/camera.js';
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
process.exit(falhas ? 1 : 0);
