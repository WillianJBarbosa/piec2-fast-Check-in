import { useEffect, useRef, useState } from 'react';
import { Icone, Svg } from './Icone';
import { useCamera } from './useCamera';
import { LIMITES, analisar, avaliar, moldura } from './qualidade';

const Botao = ({ cor = 'noite', ...p }) => (
  <button {...p} className={`flex min-h-20 items-center justify-center gap-4 rounded-2xl px-10 text-3xl font-extrabold disabled:opacity-50 ${cor === 'noite' ? 'bg-noite text-white' : cor === 'latao' ? 'bg-latao text-noite' : 'border-4 border-noite text-noite'}`} />
);

const Indicador = ({ ok, nome }) => (
  <span className={`flex items-center gap-2 rounded-full px-5 py-2 text-xl font-bold ${ok ? 'bg-emerald-100 text-emerald-900' : 'bg-amber-100 text-amber-950'}`}>
    {ok ? <Svg nome="check" className="h-6 w-6" /> : <Svg nome="alerta" className="h-6 w-6" />}{nome}
  </span>
);

/*
 * Scanner de documento: câmera ao vivo com moldura do tamanho de um cartão, três indicadores
 * (luz, foco, firmeza) e captura automática quando tudo está bom por cerca de 1,5 s.
 * A foto é recortada na moldura (só o documento). O botão manual sempre funciona.
 */
export function Scanner({ lado, dica, onFoto, onPular, rotuloPular }) {
  const [aspecto, setAspecto] = useState(16 / 9);
  const [dims, setDims] = useState(null); // { vw, vh } quando a câmera está pronta
  const [diag, setDiag] = useState(null);
  const [firmes, setFirmes] = useState(0);
  const [foto, setFoto] = useState(null);
  const [flash, setFlash] = useState(false);
  const anterior = useRef(null);
  const contador = useRef(0);

  // Câmera traseira (ou a única disponível; câmeras virtuais como DroidCam entram pelo "Trocar câmera").
  const { ligar, videoRef, erro, rotulo, podeTrocar, trocar } = useCamera();
  const [semSinal, setSemSinal] = useState(false);
  const mudos = useRef(0);
  const v = videoRef;

  // Libera a foto da memória quando é descartada ou a tela fecha.
  useEffect(() => () => { if (foto) URL.revokeObjectURL(foto.url); }, [foto]);

  const quandoPronto = () => {
    const el = v.current;
    if (!el?.videoWidth) return;
    setAspecto(el.videoWidth / el.videoHeight);
    setDims({ vw: el.videoWidth, vh: el.videoHeight });
  };

  const capturar = () => {
    const el = v.current;
    if (!el?.videoWidth) return;
    const m = moldura(el.videoWidth, el.videoHeight);
    const escala = Math.min(1, 1600 / m.w);
    const c = document.createElement('canvas');
    c.width = Math.round(m.w * escala); c.height = Math.round(m.h * escala);
    c.getContext('2d').drawImage(el, m.x, m.y, m.w, m.h, 0, 0, c.width, c.height);
    setFlash(true); setTimeout(() => setFlash(false), 180);
    c.toBlob((blob) => { if (blob) setFoto({ blob, url: URL.createObjectURL(blob) }); }, 'image/jpeg', 0.92);
  };

  // A cada 250 ms mede luz, foco e firmeza dentro da moldura e fotografa sozinho quando tudo está bom.
  useEffect(() => {
    if (!dims || foto) return;
    const t = setInterval(() => {
      const el = v.current;
      if (!el?.videoWidth) return;
      const m = moldura(el.videoWidth, el.videoHeight);
      const w = 320, h = Math.max(1, Math.round((320 * m.h) / m.w));
      const c = document.createElement('canvas'); c.width = w; c.height = h;
      const g = c.getContext('2d', { willReadFrequently: true });
      g.drawImage(el, m.x, m.y, m.w, m.h, 0, 0, w, h);
      const a = analisar(g.getImageData(0, 0, w, h).data, w, h);
      const d = avaliar(a, anterior.current);
      anterior.current = a.cinza;
      // Imagem lisa (tela verde ou preta) por 3 s = câmera sem sinal.
      mudos.current = a.nitidez < 1 ? mudos.current + 1 : 0;
      setSemSinal(mudos.current >= 12);
      setDiag(d);
      contador.current = d.pronto ? contador.current + 1 : 0;
      setFirmes(contador.current);
      if (contador.current >= LIMITES.amostrasParaCapturar) { contador.current = 0; setFirmes(0); capturar(); }
    }, 250);
    return () => clearInterval(t);
  }, [dims, foto]);

  if (erro) return <p role="alert" className="rounded-2xl bg-red-50 p-6 text-2xl text-red-900">{erro}</p>;

  const m = dims ? moldura(dims.vw, dims.vh) : null;
  const caixa = m && { left: `${(m.x / dims.vw) * 100}%`, top: `${(m.y / dims.vh) * 100}%`, width: `${(m.w / dims.vw) * 100}%`, height: `${(m.h / dims.vh) * 100}%` };
  const pronto = diag?.pronto;
  const cor = pronto ? 'border-emerald-400' : 'border-white/90';
  const mensagem = !dims ? 'Abrindo a câmera…'
    : semSinal ? 'A câmera não está enviando imagem. Toque em "Trocar câmera".'
    : !diag ? 'Coloque o documento dentro da moldura.'
    : diag.pouca ? 'Pouca luz. Vá para um local mais claro.'
    : diag.muita ? 'Luz demais ou reflexo. Incline um pouco o documento.'
    : !diag.foco ? 'Aproxime o documento e aguarde o foco.'
    : !diag.firme ? 'Segure firme…'
    : 'Perfeito! Fique parado…';

  if (foto) return (
    <div className="flex w-full flex-col items-center gap-6">
      <img src={foto.url} alt={`Foto da ${lado} do documento`} className="w-full max-w-3xl rounded-2xl border-4 border-noite" />
      <p className="text-center text-3xl font-bold">Dá para ler tudo com clareza?</p>
      <div className="flex flex-wrap justify-center gap-4">
        <Botao cor="claro" onClick={() => setFoto(null)}><Svg nome="refazer" className="h-10 w-10" />Tirar outra</Botao>
        <Botao cor="latao" onClick={() => onFoto(foto)}><Svg nome="check" className="h-10 w-10" />Está legível</Botao>
      </div>
    </div>
  );

  return (
    <div className="flex w-full flex-col items-center gap-5">
      <div className="relative w-full max-w-4xl overflow-hidden rounded-3xl bg-black" style={{ aspectRatio: aspecto }}>
        <video ref={ligar} autoPlay playsInline muted onLoadedMetadata={quandoPronto} onLoadedData={quandoPronto} className="h-full w-full object-cover" />
        {caixa && (
          <div className="pointer-events-none absolute" style={{ ...caixa, boxShadow: '0 0 0 9999px rgba(0,0,0,0.6)' }}>
            <div className={`absolute inset-0 rounded-2xl border-4 transition-colors ${cor}`} />
            {['left-0 top-0 border-l-8 border-t-8 rounded-tl-2xl', 'right-0 top-0 border-r-8 border-t-8 rounded-tr-2xl', 'bottom-0 left-0 border-b-8 border-l-8 rounded-bl-2xl', 'bottom-0 right-0 border-b-8 border-r-8 rounded-br-2xl']
              .map((c) => <span key={c} className={`absolute h-12 w-12 ${c} ${pronto ? 'border-emerald-400' : 'border-latao'}`} />)}
            {!pronto && <span className="animate-varrer absolute left-3 right-3 h-1 rounded bg-latao/80 shadow-[0_0_14px_3px_rgba(184,137,59,0.8)]" />}
          </div>
        )}
        {flash && <div className="absolute inset-0 bg-white" />}
      </div>

      <p role="status" className={`text-center text-3xl font-extrabold ${pronto ? 'text-emerald-800' : 'text-noite'}`}>{mensagem}</p>
      <div className="h-3 w-full max-w-xl overflow-hidden rounded-full bg-noite/15" aria-hidden="true">
        <div className="h-full rounded-full bg-emerald-500 transition-all" style={{ width: `${Math.min(100, (firmes / LIMITES.amostrasParaCapturar) * 100)}%` }} />
      </div>
      <div className="flex flex-wrap justify-center gap-3">
        <Indicador ok={diag?.luz} nome="Luz" /><Indicador ok={diag?.foco} nome="Foco" /><Indicador ok={diag?.firme} nome="Firme" />
      </div>
      <p className="text-center text-2xl font-medium text-tinta/80">{dica}</p>
      {rotulo && <p className="text-center text-lg text-tinta/60">Câmera: {rotulo}</p>}
      <div className="flex flex-wrap justify-center gap-4">
        <Botao disabled={!dims} onClick={capturar}><Icone nome="camera" className="h-12 w-12" />Fotografar agora</Botao>
        {podeTrocar && <Botao cor="claro" onClick={trocar}><Icone nome="camera" className="h-12 w-12" />Trocar câmera</Botao>}
        {onPular && <Botao cor="claro" onClick={onPular}>{rotuloPular}</Botao>}
      </div>
    </div>
  );
}
