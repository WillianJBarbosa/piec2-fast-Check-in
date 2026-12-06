import { useCallback, useEffect, useRef, useState } from 'react';
import { abrirCamera, chaveDe, ehVirtual, explicarErro, idDaFaixa, lembrada, lembrar, listarCameras, nota, ordenarCameras, permissaoNegada, rotuloDaFaixa, temRotulos } from './camera';

// Câmera que o próprio totem escolheu (por uso), para as telas seguintes abrirem direto, sem conferir de novo.
const AUTO = {};

/*
 * Abre a câmera certa e a mantém ligada ao <video> da tela.
 *  - Se a pessoa já escolheu uma câmera neste navegador, usa essa.
 *  - Senão escolhe sozinho, deixando as câmeras virtuais (DroidCam, Iriun, OBS...) por último.
 * papel: 'documento' (câmera traseira/externa) ou 'rosto' (câmera frontal). Cada um lembra a sua escolha.
 */
export function useCamera({ papel = 'documento', facing = papel === 'rosto' ? 'user' : 'environment', largura = 1920, altura = 1080 } = {}) {
  const chave = chaveDe(papel);
  const videoRef = useRef(null);
  const stream = useRef(null);
  const [erro, setErro] = useState(null);
  const [cameras, setCameras] = useState([]);
  const [escolha, setEscolha] = useState(() => lembrada(chave));
  const [atualId, setAtualId] = useState('');
  const [rotulo, setRotulo] = useState('');
  const [tentativa, setTentativa] = useState(0);

  // Religa o stream a cada <video> novo (a tela de prévia desmonta o vídeo).
  const ligar = useCallback((el) => {
    videoRef.current = el;
    if (el && stream.current && el.srcObject !== stream.current) el.srcObject = stream.current;
  }, []);

  useEffect(() => {
    let vivo = true, aberto;
    setErro(null);
    if (!navigator.mediaDevices?.getUserMedia) { setErro(explicarErro({ name: 'NotFoundError' })); return; }

    const pedido = { facing, largura, altura };
    (async () => {
      let lista = await listarCameras();
      const existe = (id) => !!id && lista.some((c) => c.deviceId === id);
      // Ordem de tentativa: a escolha da pessoa, a que o totem já escolheu, e as demais da melhor para a pior.
      const ordem = [];
      if (existe(escolha)) ordem.push(escolha);
      else if (!escolha && existe(AUTO[papel])) ordem.push(AUTO[papel]);
      if (temRotulos(lista) && !(escolha && existe(escolha))) {
        ordem.push(...ordenarCameras(lista, papel).map((c) => c.deviceId).filter((id) => id && !ordem.includes(id)));
      }

      let st;
      for (const id of ordem.slice(0, 4)) {
        try { st = await abrirCamera({ ...pedido, preferida: id, exato: true }); break; } catch (e) {
          if (permissaoNegada(e)) throw e; // as outras também seriam negadas
        }
      }
      if (!st) {
        st = await abrirCamera(pedido); // primeira vez (ainda sem nomes) ou nenhuma conhecida abriu: usa a padrão
        lista = await listarCameras();
        // Já com os nomes: se a padrão for pior que outra (virtual), troca.
        if (!existe(escolha)) {
          const atual = lista.find((c) => c.deviceId === idDaFaixa(st));
          const melhor = ordenarCameras(lista, papel)[0];
          if (melhor && atual && melhor.deviceId !== atual.deviceId && nota(melhor, papel) < nota(atual, papel)) {
            try {
              const novo = await abrirCamera({ ...pedido, preferida: melhor.deviceId, exato: true });
              st.getTracks().forEach((t) => t.stop());
              st = novo;
            } catch { /* fica com a padrão */ }
          }
        }
      }
      if (!vivo) { st.getTracks().forEach((t) => t.stop()); return; }
      aberto = st; stream.current = st;
      if (videoRef.current) videoRef.current.srcObject = st;
      const id = idDaFaixa(st);
      if (!existe(escolha) && id) AUTO[papel] = id;
      setAtualId(id);
      setRotulo(rotuloDaFaixa(st));
      setCameras(await listarCameras());
      st.getVideoTracks()[0]?.addEventListener('ended', () => vivo && setErro(explicarErro({ name: 'NotReadableError' })));
    })().catch((e) => vivo && setErro(explicarErro(e)));

    return () => { vivo = false; aberto?.getTracks().forEach((t) => t.stop()); if (stream.current === aberto) stream.current = null; };
  }, [escolha, tentativa, papel, facing, largura, altura]);

  // Câmera ligada ou desligada com o totem aberto (ex.: o celular conectou no DroidCam): atualiza a lista.
  useEffect(() => {
    const md = navigator.mediaDevices;
    if (!md?.addEventListener) return;
    const atualizar = async () => setCameras(await listarCameras());
    md.addEventListener('devicechange', atualizar);
    return () => md.removeEventListener('devicechange', atualizar);
  }, []);

  const escolher = (id) => { lembrar(chave, id); delete AUTO[papel]; setEscolha(id); };
  const automatica = () => { lembrar(chave, ''); delete AUTO[papel]; setEscolha(''); };
  const tentarDeNovo = () => setTentativa((n) => n + 1);

  return {
    ligar, videoRef, erro, rotulo, atualId, cameras, escolha,
    virtual: ehVirtual(rotulo), podeTrocar: cameras.length > 1,
    escolher, automatica, tentarDeNovo,
  };
}

/*
 * A imagem da câmera já está aparecendo? Olha o próprio <video> a cada instante, em vez de depender do evento
 * "loadeddata": ele pode disparar antes de o React saber da câmera nova, e um reset logo depois deixava a tela
 * esperando para sempre (botão desligado e contagem parada em "Abrindo a câmera…").
 * Devolve também a proporção da imagem, para a moldura do vídeo.
 */
export function useProntaDaCamera(videoRef, atualId) {
  const [pronta, setPronta] = useState(false);
  const [aspecto, setAspecto] = useState(16 / 9);
  useEffect(() => {
    const ver = () => {
      const el = videoRef.current;
      const ok = !!el && !!el.srcObject && el.readyState >= 2 && el.videoWidth > 0;
      setPronta(ok);
      if (ok) {
        const novo = el.videoWidth / el.videoHeight;
        setAspecto((a) => (Math.abs(a - novo) < 0.001 ? a : novo));
      }
    };
    ver();
    const t = setInterval(ver, 150);
    return () => clearInterval(t);
  }, [videoRef, atualId]);
  return { pronta, aspecto };
}
