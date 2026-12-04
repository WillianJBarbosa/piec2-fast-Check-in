import { useEffect, useRef, useState } from 'react';
import { Icone, Svg } from './Icone';
import { useCamera } from './useCamera';
import { nomeAmigavel } from './camera';
import { LIMITES, analisar, avaliar, moldura } from './qualidade';
import { Botao, Tela, useCaber } from './ui';
import { ErroCamera, TrocarCamera } from './Seletor';

const Indicador = ({ ok, nome }) => (
  <span className={`flex items-center gap-1.5 rounded-full px-4 py-1.5 text-lg font-bold backdrop-blur ${ok ? 'bg-emerald-600/90 text-white' : 'bg-black/60 text-white'}`}>
    {ok ? <Svg nome="check" className="h-5 w-5" /> : <span className="h-3 w-3 rounded-full bg-amber-400" />}{nome}
  </span>
);

/*
 * Scanner de documento: câmera ao vivo com moldura do tamanho de um cartão, três indicadores
 * (luz, foco, firmeza) e captura automática quando tudo está bom por cerca de 1,5 s.
 * A foto é recortada na moldura (só o documento). O botão manual sempre funciona.
 */
export function Scanner({ lado, titulo, icone, dica, onFoto, onVoltar, onPular, rotuloPular }) {
  const [aspecto, setAspecto] = useState(16 / 9);
  const [dims, setDims] = useState(null); // { vw, vh } quando a câmera está pronta
  const [diag, setDiag] = useState(null);
  const [firmes, setFirmes] = useState(0);
  const [foto, setFoto] = useState(null);
  const [flash, setFlash] = useState(false);
  const [semSinal, setSemSinal] = useState(false);
  const [escura, setEscura] = useState(false);
  const [seletor, setSeletor] = useState(false); // janela "Trocar câmera" aberta: a foto automática espera
  const anterior = useRef(null);
  const contador = useRef(0);
  const mudos = useRef(0);
  const escuros = useRef(0);

  const cam = useCamera({ papel: 'documento' });
  const { ligar, videoRef: v, erro, rotulo, virtual } = cam;
  const [areaRef, caixaVideo] = useCaber(aspecto, 8);

  // Libera a foto da memória quando é descartada ou a tela fecha.
  useEffect(() => () => { if (foto) URL.revokeObjectURL(foto.url); }, [foto]);
  // Trocou de câmera: recomeça a leitura do zero.
  useEffect(() => { setDims(null); setDiag(null); setSemSinal(false); setEscura(false); mudos.current = 0; escuros.current = 0; contador.current = 0; setFirmes(0); }, [cam.atualId]);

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
    if (!dims || foto || seletor) return;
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
      // Quase preta por 3 s: o "Pouca luz" não ajuda quando o problema é a câmera (virtual, tampada).
      escuros.current = a.brilho < 25 ? escuros.current + 1 : 0;
      setEscura(escuros.current >= 12);
      setDiag(d);
      contador.current = d.pronto ? contador.current + 1 : 0;
      setFirmes(contador.current);
      if (contador.current >= LIMITES.amostrasParaCapturar) { contador.current = 0; setFirmes(0); capturar(); }
    }, 250);
    return () => clearInterval(t);
  }, [dims, foto, seletor]);

  const cabecalho = { titulo, icone, voltar: onVoltar };
  if (erro) return <Tela {...cabecalho} voltar={onVoltar}><ErroCamera cam={cam} /></Tela>;

  if (foto) return (
    <Tela {...cabecalho} titulo={`A ${lado} ficou boa?`} icone={null} cheio
      acoes={<>
        <Botao cor="claro" onClick={() => setFoto(null)}><Svg nome="refazer" className="h-8 w-8" />Tirar outra</Botao>
        <Botao cor="ouro" onClick={() => onFoto(foto)}><Svg nome="check" className="h-8 w-8" />Está legível</Botao>
      </>}>
      <div className="flex min-h-0 w-full flex-1 items-center justify-center">
        <img src={foto.url} alt={`Foto da ${lado} do documento`} className="max-h-full max-w-full rounded-2xl border-4 border-vinho shadow-cartao" />
      </div>
      <p className="text-center text-2xl font-bold">Dá para ler tudo com clareza?</p>
    </Tela>
  );

  const m = dims ? moldura(dims.vw, dims.vh) : null;
  const caixa = m && { left: `${(m.x / dims.vw) * 100}%`, top: `${(m.y / dims.vh) * 100}%`, width: `${(m.w / dims.vw) * 100}%`, height: `${(m.h / dims.vh) * 100}%` };
  const pronto = diag?.pronto;
  const virtualSemImagem = virtual && (semSinal || escura);
  const mensagem = !dims ? 'Abrindo a câmera…'
    : virtualSemImagem ? 'A câmera virtual está sem imagem. Abra o programa no celular ou toque em "Trocar câmera".'
    : semSinal ? 'A câmera não está enviando imagem. Toque em "Trocar câmera".'
    : !diag ? 'Coloque o documento dentro da moldura.'
    : diag.pouca ? 'Pouca luz. Vá para um local mais claro.'
    : diag.muita ? 'Luz demais ou reflexo. Incline um pouco o documento.'
    : !diag.foco ? 'Aproxime o documento e aguarde o foco.'
    : !diag.firme ? 'Segure firme…'
    : 'Perfeito! Fique parado…';
  const problemaCamera = virtualSemImagem || semSinal;

  return (
    <Tela {...cabecalho} cheio
      acoes={<>
        <TrocarCamera cam={cam} aberto={seletor} aoMudar={setSeletor} />
        {onPular && <Botao cor="claro" className="max-sm:col-span-2" onClick={onPular}>{rotuloPular}</Botao>}
        <Botao cor="ouro" disabled={!dims} onClick={capturar}><Icone nome="camera" className="h-9 w-9" />Fotografar agora</Botao>
      </>}>
      <div ref={areaRef} className="flex min-h-0 w-full flex-1 flex-col items-center justify-center gap-4">
        <div className="relative overflow-hidden rounded-3xl bg-black shadow-cartao" style={{ width: caixaVideo.w || '100%', height: caixaVideo.h || undefined, aspectRatio: caixaVideo.w ? undefined : aspecto }}>
          <video ref={ligar} autoPlay playsInline muted onLoadedMetadata={quandoPronto} onLoadedData={quandoPronto} className="h-full w-full object-cover" />
          {caixa && (
            <div className="pointer-events-none absolute" style={{ ...caixa, boxShadow: '0 0 0 9999px rgba(30, 6, 12, 0.62)' }}>
              <div className={`absolute inset-0 rounded-2xl border-4 transition-colors ${pronto ? 'border-emerald-400' : 'border-white/90'}`} />
              {['left-0 top-0 border-l-8 border-t-8 rounded-tl-2xl', 'right-0 top-0 border-r-8 border-t-8 rounded-tr-2xl', 'bottom-0 left-0 border-b-8 border-l-8 rounded-bl-2xl', 'bottom-0 right-0 border-b-8 border-r-8 rounded-br-2xl']
                .map((c) => <span key={c} className={`absolute h-10 w-10 sm:h-12 sm:w-12 ${c} ${pronto ? 'border-emerald-400' : 'border-ouro'}`} />)}
              {!pronto && !problemaCamera && <span className="varredura absolute left-3 right-3 h-1 rounded bg-ouro/90 shadow-[0_0_14px_3px_rgba(224,169,58,0.8)]" />}
            </div>
          )}
          {flash && <div className="absolute inset-0 bg-white" />}
          {rotulo && <span className="absolute left-3 top-3 flex max-w-[70%] items-center gap-2 truncate rounded-full bg-black/60 px-3 py-1 text-base font-medium text-white backdrop-blur"><Icone nome="camera" className="h-4 w-4" />{nomeAmigavel(rotulo)}</span>}
          <div className="absolute inset-x-0 bottom-3 flex flex-wrap justify-center gap-2 px-3">
            <Indicador ok={diag?.luz} nome="Luz" /><Indicador ok={diag?.foco} nome="Foco" /><Indicador ok={diag?.firme} nome="Firme" />
          </div>
        </div>
        <p role="status" className={`text-center font-titulo text-2xl font-extrabold sm:text-3xl ${pronto ? 'text-emerald-800' : problemaCamera ? 'text-red-800' : 'text-vinho-escuro'}`}>{mensagem}</p>
        <div className="h-3 w-full max-w-xl overflow-hidden rounded-full bg-vinho/15" aria-hidden="true">
          <div className="h-full rounded-full bg-emerald-500 transition-all" style={{ width: `${Math.min(100, (firmes / LIMITES.amostrasParaCapturar) * 100)}%` }} />
        </div>
        <p className="text-center text-xl font-medium text-tinta/75">{dica}</p>
      </div>
    </Tela>
  );
}
