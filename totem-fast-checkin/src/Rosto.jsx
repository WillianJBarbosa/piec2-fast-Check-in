import { useEffect, useState } from 'react';
import { Icone, Svg } from './Icone';
import { useCamera } from './useCamera';
import { nomeAmigavel } from './camera';
import { Botao, Tela, useCaber } from './ui';
import { ErroCamera, TrocarCamera } from './Seletor';

/* Oval-guia: escurece em volta e deixa só o rosto aceso. */
export const Oval = ({ cor = 'border-ouro' }) => (
  <div className="pointer-events-none absolute inset-0">
    <div className={`absolute inset-0 m-auto h-[86%] w-[44%] rounded-[50%] border-4 ${cor}`} style={{ boxShadow: '0 0 0 9999px rgba(30, 6, 12, 0.58)' }} />
  </div>
);

/* Foto do rosto (selfie): câmera frontal espelhada, oval-guia e botão grande. A API compara com a foto do documento. */
export function Rosto({ titulo, icone, onFoto, onVoltar }) {
  const cam = useCamera({ papel: 'rosto', largura: 1280, altura: 720 });
  const { ligar, videoRef: v, erro, rotulo } = cam;
  const [foto, setFoto] = useState(null);
  const [pronta, setPronta] = useState(false);
  const [aspecto, setAspecto] = useState(16 / 9);
  const [areaRef, caixa] = useCaber(aspecto, 4.5);
  // Libera a foto da memória quando ela é descartada ou a tela fecha.
  useEffect(() => () => { if (foto) URL.revokeObjectURL(foto.url); }, [foto]);
  useEffect(() => { setPronta(false); }, [cam.atualId]);
  const aoCarregar = () => { const el = v.current; if (el?.videoWidth) setAspecto(el.videoWidth / el.videoHeight); setPronta(true); };
  const tirar = () => {
    const el = v.current, c = document.createElement('canvas');
    c.width = el.videoWidth; c.height = el.videoHeight;
    c.getContext('2d').drawImage(el, 0, 0);
    c.toBlob((blob) => blob && setFoto({ blob, url: URL.createObjectURL(blob) }), 'image/jpeg', 0.92);
  };

  if (erro) return <Tela titulo={titulo} icone={icone} voltar={onVoltar}><ErroCamera cam={cam} /></Tela>;

  if (foto) return (
    <Tela titulo="A foto ficou boa?" cheio
      acoes={<>
        <Botao cor="claro" onClick={() => setFoto(null)}><Svg nome="refazer" className="h-8 w-8" />Tirar outra</Botao>
        <Botao cor="ouro" onClick={() => onFoto(foto)}><Svg nome="check" className="h-8 w-8" />Usar esta foto</Botao>
      </>}>
      <div className="flex min-h-0 w-full flex-1 items-center justify-center">
        {/* Espelhada, como o hóspede se viu ao vivo (o arquivo enviado não é espelhado). */}
        <img src={foto.url} alt="Foto do seu rosto" className="max-h-full max-w-full -scale-x-100 rounded-2xl border-4 border-vinho shadow-cartao" />
      </div>
      <p className="text-center text-2xl font-bold">Seu rosto aparece por inteiro e bem iluminado?</p>
    </Tela>
  );

  return (
    <Tela titulo={titulo} icone={icone} voltar={onVoltar} cheio
      acoes={<>
        <TrocarCamera cam={cam} />
        <Botao cor="ouro" disabled={!pronta} onClick={tirar}><Icone nome="camera" className="h-9 w-9" />{pronta ? 'Tirar foto' : 'Abrindo a câmera…'}</Botao>
      </>}>
      <div ref={areaRef} className="flex min-h-0 w-full flex-1 flex-col items-center justify-center gap-4">
        <div className="relative overflow-hidden rounded-3xl bg-black shadow-cartao" style={{ width: caixa.w || '100%', height: caixa.h || undefined, aspectRatio: caixa.w ? undefined : aspecto }}>
          <video ref={ligar} autoPlay playsInline muted onLoadedData={aoCarregar} className="h-full w-full -scale-x-100 object-cover" />
          <Oval />
          {rotulo && <span className="absolute left-3 top-3 flex max-w-[70%] items-center gap-2 truncate rounded-full bg-black/60 px-3 py-1 text-base font-medium text-white backdrop-blur"><Icone nome="camera" className="h-4 w-4" />{nomeAmigavel(rotulo)}</span>}
        </div>
        <p className="text-center font-titulo text-2xl font-extrabold text-vinho-escuro sm:text-3xl">Olhe para a tela e deixe o rosto dentro do oval.</p>
      </div>
    </Tela>
  );
}
