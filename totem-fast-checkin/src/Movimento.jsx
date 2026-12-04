import { useEffect, useRef, useState } from 'react';
import { useCamera } from './useCamera';
import { nomeAmigavel } from './camera';
import { Icone } from './Icone';
import { Botao, Tela, useCaber } from './ui';
import { ErroCamera, TrocarCamera } from './Seletor';
import { Oval } from './Rosto';

const SEGUNDOS = 3;

// Segunda selfie da prova de vida simples: o hóspede vira o rosto devagar e o totem fotografa sozinho
// depois de uma contagem. A API confere se houve movimento; não é uma prova forte (veja o README).
export function Movimento({ titulo, icone, onFoto, onVoltar }) {
  const cam = useCamera({ papel: 'rosto', largura: 1280, altura: 720 });
  const { ligar, videoRef: v, erro, rotulo } = cam;
  const [pronta, setPronta] = useState(false);
  const [restante, setRestante] = useState(SEGUNDOS);
  const [seletor, setSeletor] = useState(false); // janela "Trocar câmera" aberta: a contagem espera
  const [aspecto, setAspecto] = useState(16 / 9);
  const [areaRef, caixa] = useCaber(aspecto, 4.5);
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

  useEffect(() => { setPronta(false); }, [cam.atualId]);
  // A contagem só começa quando a câmera já está mostrando imagem.
  useEffect(() => {
    if (!pronta || seletor) return;
    setRestante(SEGUNDOS);
    const t = setInterval(() => setRestante((r) => r - 1), 1000);
    return () => clearInterval(t);
  }, [pronta, seletor]);
  useEffect(() => { if (pronta && !seletor && restante <= 0) tirar(); }, [restante, pronta, seletor]);

  if (erro) return (
    <Tela titulo={titulo} icone={icone} voltar={onVoltar}
      acoes={<Botao cor="claro" onClick={() => onFoto(null)}>Continuar sem esta etapa</Botao>}>
      <ErroCamera cam={cam} />
    </Tela>
  );
  return (
    <Tela titulo={titulo} icone={icone} voltar={onVoltar} cheio
      acoes={<>
        <TrocarCamera cam={cam} aberto={seletor} aoMudar={setSeletor} />
        <Botao cor="claro" className="max-sm:col-span-2" onClick={() => onFoto(null)}>Não consigo virar o rosto</Botao>
        <Botao cor="ouro" disabled={!pronta} onClick={tirar}><Icone nome="camera" className="h-9 w-9" />Tirar agora</Botao>
      </>}>
      <div ref={areaRef} className="flex min-h-0 w-full flex-1 flex-col items-center justify-center gap-4">
        <div className="relative overflow-hidden rounded-3xl bg-black shadow-cartao" style={{ width: caixa.w || '100%', height: caixa.h || undefined, aspectRatio: caixa.w ? undefined : aspecto }}>
          <video ref={ligar} autoPlay playsInline muted onLoadedData={() => { const el = v.current; if (el?.videoWidth) setAspecto(el.videoWidth / el.videoHeight); setPronta(true); }} className="h-full w-full -scale-x-100 object-cover" />
          <Oval />
          {pronta && !seletor && restante > 0 && (
            <div className="absolute right-4 top-4 flex h-24 w-24 items-center justify-center rounded-full bg-vinho-escuro/85 font-titulo text-6xl font-extrabold text-creme" aria-hidden="true">{restante}</div>
          )}
          {rotulo && <span className="absolute left-3 top-3 flex max-w-[60%] items-center gap-2 truncate rounded-full bg-black/60 px-3 py-1 text-base font-medium text-white backdrop-blur"><Icone nome="camera" className="h-4 w-4" />{nomeAmigavel(rotulo)}</span>}
        </div>
        <p role="status" className="text-center font-titulo text-2xl font-extrabold text-vinho-escuro sm:text-3xl">
          {pronta ? 'Vire o rosto devagar para o lado, sem tirar os olhos da câmera.' : 'Abrindo a câmera…'}
        </p>
      </div>
    </Tela>
  );
}
