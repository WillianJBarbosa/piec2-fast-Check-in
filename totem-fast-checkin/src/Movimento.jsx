import { useEffect, useRef, useState } from 'react';
import { useCamera } from './useCamera';
import { Icone } from './Icone';

const SEGUNDOS = 3;

// Segunda selfie da prova de vida simples: o hóspede vira o rosto devagar e o totem fotografa sozinho
// depois de uma contagem. A API confere se houve movimento; não é uma prova forte (veja o README).
export function Movimento({ onFoto, Botao }) {
  const { ligar, videoRef: v, erro, podeTrocar, trocar } = useCamera({ facing: 'user', largura: 1280, altura: 720 });
  const [pronta, setPronta] = useState(false);
  const [restante, setRestante] = useState(SEGUNDOS);
  const feita = useRef(false);

  const tirar = () => {
    const el = v.current;
    if (feita.current || !el?.videoWidth) return;
    feita.current = true;
    const c = document.createElement('canvas');
    c.width = el.videoWidth; c.height = el.videoHeight;
    c.getContext('2d').drawImage(el, 0, 0);
    c.toBlob((blob) => (blob ? onFoto({ blob, url: URL.createObjectURL(blob) }) : (feita.current = false)), 'image/jpeg', 0.92);
  };

  // A contagem só começa quando a câmera já está mostrando imagem.
  useEffect(() => {
    if (!pronta) return;
    setRestante(SEGUNDOS);
    const t = setInterval(() => setRestante((r) => r - 1), 1000);
    return () => clearInterval(t);
  }, [pronta]);
  useEffect(() => { if (pronta && restante <= 0) tirar(); }, [restante, pronta]);

  if (erro) return (
    <div className="flex flex-col items-center gap-6">
      <p role="alert" className="rounded-2xl bg-red-50 p-6 text-2xl text-red-900">{erro}</p>
      <Botao cor="claro" onClick={() => onFoto(null)}>Continuar sem esta etapa</Botao>
    </div>
  );
  return (
    <div className="flex w-full flex-col items-center gap-6">
      <div className="relative w-full max-w-3xl overflow-hidden rounded-3xl bg-black">
        <video ref={ligar} autoPlay playsInline muted onLoadedData={() => setPronta(true)} className="w-full -scale-x-100" />
        <div className="pointer-events-none absolute inset-0 m-auto h-4/5 w-1/2 rounded-[50%] border-8 border-white/90" />
        {pronta && restante > 0 && (
          <div className="absolute right-4 top-4 flex h-24 w-24 items-center justify-center rounded-full bg-noite/80 text-6xl font-extrabold text-white" aria-hidden="true">{restante}</div>
        )}
      </div>
      <p role="status" className="text-center text-3xl font-bold text-noite">
        {pronta ? 'Vire o rosto devagar para o lado, sem tirar os olhos da câmera.' : 'Abrindo a câmera…'}
      </p>
      <div className="flex flex-wrap justify-center gap-4">
        <Botao disabled={!pronta} onClick={tirar}><Icone nome="camera" className="h-12 w-12" />Tirar agora</Botao>
        {podeTrocar && <Botao cor="claro" onClick={trocar}>Trocar câmera</Botao>}
        <Botao cor="claro" onClick={() => onFoto(null)}>Não consigo virar o rosto</Botao>
      </div>
    </div>
  );
}
