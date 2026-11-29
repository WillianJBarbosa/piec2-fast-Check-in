import { useCallback, useEffect, useRef, useState } from 'react';
import { abrirCamera, lembrada, lembrar, listarCameras, proxima } from './camera';

const CHAVE = 'totem.camera';

// Abre a câmera, guarda o stream e o religa a cada <video> novo (a tela de prévia desmonta o vídeo).
export function useCamera({ facing = 'environment', largura = 1920, altura = 1080 } = {}) {
  const videoRef = useRef(null);
  const stream = useRef(null);
  const [erro, setErro] = useState('');
  const [cameras, setCameras] = useState([]);
  const [escolha, setEscolha] = useState(() => lembrada(CHAVE));
  const [rotulo, setRotulo] = useState('');

  const ligar = useCallback((el) => {
    videoRef.current = el;
    if (el && stream.current && el.srcObject !== stream.current) el.srcObject = stream.current;
  }, []);

  useEffect(() => {
    let vivo = true, aberto;
    setErro('');
    if (!navigator.mediaDevices?.getUserMedia) { setErro('Não foi possível abrir a câmera. Procure a recepção.'); return; }
    abrirCamera({ preferida: escolha, facing, largura, altura })
      .then(async (st) => {
        if (!vivo) { st.getTracks().forEach((t) => t.stop()); return; }
        aberto = st; stream.current = st;
        if (videoRef.current) videoRef.current.srcObject = st;
        const faixa = st.getVideoTracks?.()[0];
        setRotulo(faixa?.label || '');
        setCameras(await listarCameras()); // só traz nomes depois que a permissão foi dada
      })
      .catch(() => vivo && setErro('Não foi possível abrir a câmera. Procure a recepção.'));
    return () => { vivo = false; aberto?.getTracks().forEach((t) => t.stop()); if (stream.current === aberto) stream.current = null; };
  }, [escolha, facing, largura, altura]);

  const trocar = () => {
    const faixa = stream.current?.getVideoTracks?.()[0];
    const atual = faixa?.getSettings?.().deviceId || escolha;
    const id = proxima(cameras, atual);
    lembrar(CHAVE, id); setEscolha(id);
  };

  return { ligar, videoRef, erro, rotulo, podeTrocar: cameras.length > 1, trocar };
}
