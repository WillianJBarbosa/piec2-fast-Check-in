import { useCamera } from './useCamera';
import { useEffect, useRef, useState } from 'react';
import { api, enviarDocumento, paraBase64 } from './api';
import { Icone, Svg } from './Icone';
import { Scanner } from './Scanner';
import { Conferir } from './Conferir';
import { Movimento } from './Movimento';
import { juntarFrenteEVerso } from './imagem';

const PASSOS = [['consent', 'Autorização'], ['noites', 'Estadia'], ['frente', 'Frente'], ['verso', 'Verso'], ['selfie', 'Seu rosto'], ['conferir', 'Conferir'], ['fim', 'Pronto']];
const ICONE_PASSO = { noites: <Icone nome="predio" className="h-9 w-9" />, consent: <Svg nome="cadeado" className="h-9 w-9" />, frente: <Icone nome="documento" className="h-9 w-9" />, verso: <Icone nome="documento" className="h-9 w-9" />, selfie: <Icone nome="pessoa" className="h-9 w-9" />, conferir: <Svg nome="check" className="h-9 w-9" />, fim: <Icone nome="chaves" className="h-9 w-9" /> };
const dia = (n) => new Date(Date.now() + n * 864e5).toLocaleDateString('sv-SE');
const VAZIO = { fullName: '', cpf: '', dateOfBirth: '', documentType: 'RG', documentNumber: '' };
const Grande = ({ cor = 'noite', ...p }) => (
  <button {...p} className={`flex min-h-20 items-center justify-center gap-4 rounded-2xl px-10 text-3xl font-extrabold disabled:opacity-50 ${cor === 'noite' ? 'bg-noite text-white' : cor === 'latao' ? 'bg-latao text-noite' : 'border-4 border-noite text-noite'}`} />
);

/* Câmera ao vivo com moldura-guia e botão grande de foto */
function Camera({ frente, onFoto, assistido }) {
  const { ligar, videoRef: v, erro, rotulo, podeTrocar, trocar } = useCamera({ facing: frente ? 'user' : 'environment', largura: 1280, altura: 720 });
  const [foto, setFoto] = useState(null);
  const [pronta, setPronta] = useState(false);
  // Libera a foto da memória do navegador quando ela é descartada ou a tela fecha.
  useEffect(() => () => { if (foto) URL.revokeObjectURL(foto.url); }, [foto]);
  const tirar = () => {
    const el = v.current, c = document.createElement('canvas');
    c.width = el.videoWidth; c.height = el.videoHeight;
    c.getContext('2d').drawImage(el, 0, 0);
    c.toBlob((blob) => blob && setFoto({ blob, url: URL.createObjectURL(blob) }), 'image/jpeg', 0.92);
  };
  if (erro) return <p role="alert" className="rounded-2xl bg-red-50 p-6 text-2xl text-red-900">{erro}</p>;
  return (
    <div className="flex flex-col items-center gap-6">
      <div className="relative w-full max-w-3xl overflow-hidden rounded-3xl bg-black">
        {foto ? <img src={foto.url} alt="Foto tirada" className="w-full" /> : (
          <>
            <video ref={ligar} autoPlay playsInline muted onLoadedData={() => setPronta(true)} className={`w-full ${frente ? '-scale-x-100' : ''}`} />
            <div className={`pointer-events-none absolute inset-0 m-auto border-8 border-white/90 ${frente ? 'h-4/5 w-1/2 rounded-[50%]' : 'h-3/4 w-5/6 rounded-3xl'}`} />
          </>
        )}
      </div>
      <p className="text-center text-2xl font-medium">
        {foto ? 'A foto ficou boa? Dá para ler tudo?' : frente ? 'Olhe para a tela e deixe o rosto dentro do oval.' : assistido ? 'Atendente: aponte o documento para a câmera, dentro da moldura.' : 'Coloque o documento aberto dentro da moldura, bem iluminado.'}
      </p>
      {foto ? (
        <div className="flex flex-wrap justify-center gap-4">
          <Grande cor="claro" onClick={() => setFoto(null)}><Svg nome="refazer" className="h-10 w-10" />Tirar outra</Grande>
          <Grande cor="latao" onClick={() => onFoto(foto)}><Svg nome="check" className="h-10 w-10" />Usar esta foto</Grande>
        </div>
      ) : (
        <div className="flex flex-wrap justify-center gap-4">
          <Grande disabled={!pronta} onClick={tirar}><Icone nome="camera" className="h-12 w-12" />{pronta ? 'Tirar foto' : 'Abrindo a câmera…'}</Grande>
          {podeTrocar && <Grande cor="claro" onClick={trocar}>Trocar câmera</Grande>}
        </div>
      )}
      {rotulo && !foto && <p className="text-lg text-tinta/60">Câmera: {rotulo}</p>}
    </div>
  );
}

export default function App() {
  const [etapa, setEtapa] = useState('inicio');
  const [aceito, setAceito] = useState(false);
  const [frente, setFrente] = useState(null);
  const [verso, setVerso] = useState(null);
  const [fotosUrl, setFotosUrl] = useState(null);
  const urls = useRef(null);
  const [selfie, setSelfie] = useState(null);
  const [movimento, setMovimento] = useState(null); // segunda selfie (prova de vida simples)
  const [dados, setDados] = useState(VAZIO);
  const [motivos, setMotivos] = useState([]);
  const [noites, setNoites] = useState(1);
  const [stayId, setStayId] = useState(null);
  const [guestId, setGuestId] = useState(null);
  const [original, setOriginal] = useState('');
  const [manual, setManual] = useState(false);
  const [revisar, setRevisar] = useState(false);
  const [falha, setFalha] = useState('');
  const [faltou, setFaltou] = useState([]); // campos que o OCR não leu (modo digitação)
  const [erro, setErro] = useState('');
  const [ocupado, setOcupado] = useState(false);
  const [ajuda, setAjuda] = useState(false);
  const [assistido, setAssistido] = useState(false);
  const [faceOk, setFaceOk] = useState(false);
  const [fnrhId, setFnrhId] = useState(null);
  const [confirmada, setConfirmada] = useState(false);
  const execucao = useRef(0);

  const soltarFotos = () => { if (urls.current) { Object.values(urls.current).forEach((u) => u && URL.revokeObjectURL(u)); urls.current = null; } setFotosUrl(null); };
  const recomecar = () => { soltarFotos(); execucao.current++; setFaceOk(false); setFnrhId(null); setConfirmada(false); setEtapa('inicio'); setAceito(false); setFrente(null); setVerso(null); setSelfie(null); setMovimento(null); setDados(VAZIO); setMotivos([]); setNoites(1); setErro(''); setAjuda(false); setAssistido(false); setStayId(null); setGuestId(null); setOriginal(''); setManual(false); setRevisar(false); setFalha(''); setFaltou([]); };

  // Sem toque por 90 s: volta ao início e apaga fotos e dados da memória.
  // Não conta enquanto o sistema lê o documento ('ler') nem na tela final, que tem tempo próprio.
  useEffect(() => {
    if (etapa === 'inicio' || etapa === 'ler' || etapa === 'fim') return;
    let t = setTimeout(recomecar, 90000);
    const r = () => { clearTimeout(t); t = setTimeout(recomecar, 90000); };
    addEventListener('pointerdown', r); addEventListener('keydown', r);
    return () => { clearTimeout(t); removeEventListener('pointerdown', r); removeEventListener('keydown', r); };
  }, [etapa]);
  // Tela final: espera a recepção confirmar a ficha no painel. Sem confirmação, volta ao início em 2 min.
  useEffect(() => {
    if (etapa !== 'fim') return;
    const t = setTimeout(recomecar, confirmada ? 20000 : 120000);
    return () => clearTimeout(t);
  }, [etapa, confirmada]);
  useEffect(() => {
    if (etapa !== 'fim' || !fnrhId || confirmada) return;
    const t = setInterval(async () => {
      try { if ((await api(`/fnrh-registrations/${fnrhId}`)).status === 'CONFIRMED') setConfirmada(true); } catch { /* tenta de novo */ }
    }, 5000);
    return () => clearInterval(t);
  }, [etapa, fnrhId, confirmada]);

  const aoFrente = (foto) => { setFrente(foto); setEtapa('verso'); };
  // Sem o aceite de biometria, o rosto nem é fotografado: o documento segue direto para a leitura.
  const aoVerso = (foto) => { setVerso(foto); if (faceOk) setEtapa('selfie'); else processar(null, frente, foto); };

  async function garantirEstadia() {
    if (stayId) return stayId;
    const hoteis = await api('/hotels');
    const hotel = (hoteis.content ?? hoteis).find((h) => !import.meta.env.VITE_HOTEL_ID || h.id === import.meta.env.VITE_HOTEL_ID);
    if (!hotel) throw new Error('Nenhum hotel cadastrado neste totem.');
    const e = await api('/stays', { method: 'POST', body: { hotelId: hotel.id, arrivalDate: dia(0), departureDate: dia(noites) } });
    setStayId(e.id);
    return e.id;
  }
  // A comparação facial não bloqueia o check-in e o hóspede não vê o resultado: a recepção
  // vê a coluna "Rosto" no painel e confere pessoalmente quando preciso.
  async function compararRosto(fnrh, guest, docBlob, selfieBlob, movimentoBlob) {
    try {
      await api(`/guests/${guest}/consents`, { method: 'POST', body: { purpose: 'BIOMETRIA_FACIAL' } });
      await api(`/fnrh-registrations/${fnrh}/face-check`, { method: 'POST', body: {
        documentImage: await paraBase64(docBlob), selfieImage: await paraBase64(selfieBlob),
        ...(movimentoBlob ? { movementImage: await paraBase64(movimentoBlob) } : {}),
      } });
    } catch { /* fica "Não verificado" no painel */ }
  }
  // Envia o documento: a API lê (OCR), cria o hóspede e a ficha pendente. Se faltar algum campo, nada é salvo.
  async function processar(fotoSelfie, fF = frente, fV = verso, fM = movimento) {
    const id = ++execucao.current;
    setSelfie(fotoSelfie); setMovimento(fM); setFrente(fF); setVerso(fV); setEtapa('ler'); setErro(''); setFalha('');
    try {
      const sid = await garantirEstadia();
      // Frente e verso viram uma imagem só para a leitura; a comparação do rosto usa só a frente.
      const imagem = fV ? await juntarFrenteEVerso(fF.blob, fV.blob) : fF.blob;
      const r = await enviarDocumento(sid, imagem);
      if (id !== execucao.current) return; // o totem voltou ao início enquanto lia
      const x = r.extracted;
      const d = { fullName: x.fullName, cpf: x.cpf, dateOfBirth: x.dateOfBirth, documentType: x.documentType, documentNumber: x.documentNumber };
      setDados(d); setOriginal(JSON.stringify(d)); setGuestId(r.fnrh.guestId); setFnrhId(r.fnrh.id);
      setRevisar(r.reviewRequired); setMotivos(r.reviewReasons ?? []);
      if (faceOk && fotoSelfie) await compararRosto(r.fnrh.id, r.fnrh.guestId, fF.blob, fotoSelfie.blob, fM?.blob);
      if (id !== execucao.current) return;
      // Miniaturas só para o hóspede comparar na conferência. Liberadas ao enviar ou ao reiniciar.
      soltarFotos();
      urls.current = { frente: URL.createObjectURL(fF.blob), verso: fV ? URL.createObjectURL(fV.blob) : null };
      setFotosUrl(urls.current);
      setFrente(null); setVerso(null); setSelfie(null); setMovimento(null); setEtapa('conferir');
    } catch (e) {
      if (id !== execucao.current) return;
      if (e.codigo === 'DOCUMENTO_INCOMPLETO') { digitarFaltantes(e.faltou, fF, fV); return; }
      setFalha(e.message); setEtapa('falha');
    }
  }
  // O OCR leu só parte do documento e a API não grava nada incompleto: o hóspede digita os dados
  // vendo as fotos que acabou de tirar. Frente e selfie ficam na memória para comparar o rosto no envio.
  function digitarFaltantes(campos, fF, fV) {
    soltarFotos();
    urls.current = { frente: URL.createObjectURL(fF.blob), verso: fV ? URL.createObjectURL(fV.blob) : null };
    setFotosUrl(urls.current);
    setManual(true); setDados(VAZIO); setOriginal(''); setMotivos([]); setRevisar(false); setFaltou(campos ?? []);
    setEtapa('conferir');
  }
  async function enviar() {
    setOcupado(true); setErro('');
    try {
      const corpo = { ...dados, cpf: dados.cpf.replace(/\D/g, ''), consentAccepted: true };
      if (manual) {
        const sid = await garantirEstadia();
        const g = await api('/guests', { method: 'POST', body: corpo });
        const fr = await api('/fnrh-registrations', { method: 'POST', body: { stayId: sid, guestId: g.id } });
        setFnrhId(fr.id);
        if (faceOk && selfie && frente) await compararRosto(fr.id, g.id, frente.blob, selfie.blob, movimento?.blob);
      } else if (JSON.stringify(dados) !== original) {
        await api(`/guests/${guestId}`, { method: 'PUT', body: corpo });
      }
      soltarFotos(); setSelfie(null); setMovimento(null); setFrente(null); setVerso(null); setEtapa('fim');
    } catch (e) { setErro(e.message); }
    setOcupado(false);
  }
  const passos = faceOk ? PASSOS : PASSOS.filter(([id]) => id !== 'selfie');
  const idx = passos.findIndex(([id]) => id === (etapa === 'virar' ? 'selfie' : etapa === 'ler' || etapa === 'falha' ? (faceOk ? 'selfie' : 'verso') : etapa));

  if (etapa === 'inicio') return (
    <main className="relative flex min-h-screen flex-col justify-end">
      <img src="/img/saguao-totem.jpg" alt="" className="absolute inset-0 h-full w-full object-cover object-[65%_50%]" />
      <div className="absolute inset-0 bg-gradient-to-t from-noite via-noite/70 to-transparent" />
      <div className="relative flex flex-col items-center gap-8 px-8 pb-24 pt-72 text-center text-white">
        <Icone nome="predio" className="h-28 w-28 text-latao" />
        <h1 className="text-6xl font-extrabold">Bem-vindo ao hotel</h1>
        <p className="max-w-2xl text-3xl">Faça seu check-in aqui, em poucos minutos. Tenha em mãos seu RG ou sua CNH.</p>
        <Grande cor="latao" onClick={() => setEtapa('consent')}>Começar o check-in</Grande>
      </div>
    </main>
  );

  return (
    <div className="flex min-h-screen flex-col">
      <header className="bg-noite px-3 py-4 text-white sm:px-6 sm:py-5">
        <ol className="mx-auto flex max-w-4xl justify-between gap-1">
          {passos.map(([id, nome], i) => (
            <li key={id} aria-current={i === idx ? 'step' : undefined} aria-label={nome} className={`flex min-w-0 flex-1 flex-col items-center gap-1 text-center text-base font-bold leading-tight sm:text-lg ${i === idx ? 'text-latao' : i < idx ? 'text-white' : 'text-white/40'}`}>
              {ICONE_PASSO[id]}
              {/* No celular só o passo atual mostra o nome; em tela grande todos mostram. */}
              <span className={i === idx ? '' : 'hidden sm:inline'}>{nome}</span>
            </li>
          ))}
        </ol>
      </header>

      <main className={`mx-auto flex w-full max-w-4xl flex-1 flex-col items-center gap-8 px-6 pt-10 ${etapa === 'conferir' ? 'pb-4' : 'pb-40'}`}>
        {etapa === 'consent' && (<>
          <Svg nome="cadeado" className="h-28 w-28 text-noite" />
          <h1 className="text-5xl font-extrabold text-noite">Antes de começar</h1>
          <p className="text-center text-3xl leading-snug">Vamos ler a frente e o verso do seu documento para fazer o seu check-in e preencher a ficha de hóspede (FNRH). Seus dados serão usados só para isso, e as fotos não ficam guardadas.</p>
          <label className="flex items-center gap-5 rounded-2xl border-4 border-noite p-6 text-3xl font-bold">
            <input type="checkbox" checked={aceito} onChange={(e) => setAceito(e.target.checked)} className="h-12 w-12 accent-latao" />
            Eu concordo
          </label>
          <label className="flex items-start gap-5 rounded-2xl border-4 border-noite/40 p-6 text-2xl font-medium">
            <input type="checkbox" checked={faceOk} onChange={(e) => setFaceOk(e.target.checked)} className="mt-1 h-10 w-10 shrink-0 accent-latao" />
            <span><b>Opcional:</b> aceito que meu rosto seja comparado com a foto do documento. Se não aceitar, a recepção confere pessoalmente e nenhuma foto do seu rosto é tirada.</span>
          </label>
          <Grande disabled={!aceito} onClick={() => setEtapa('noites')}>Continuar</Grande>
        </>)}

        {etapa === 'noites' && (<>
          <Icone nome="predio" className="h-24 w-24 text-noite" />
          <h1 className="text-5xl font-extrabold text-noite">Quantas noites vai ficar?</h1>
          <div className="flex items-center gap-10 text-7xl font-extrabold">
            <Grande cor="claro" aria-label="Menos uma noite" onClick={() => setNoites(Math.max(1, noites - 1))}>−</Grande>{noites}
            <Grande cor="claro" aria-label="Mais uma noite" onClick={() => setNoites(noites + 1)}>+</Grande>
          </div>
          <p className="text-2xl">Chegada hoje, saída em {new Date(Date.now() + noites * 864e5).toLocaleDateString('pt-BR')}.</p>
          <Grande onClick={() => setEtapa('frente')}>Continuar</Grande>
        </>)}

        {etapa === 'frente' && (<>
          <Icone nome="documento" className="h-24 w-24 text-noite" />
          <h1 className="text-5xl font-extrabold text-noite">Mostre a FRENTE do documento</h1>
          <Scanner key="frente" lado="frente" onFoto={aoFrente}
            dica={assistido ? 'Atendente: aponte a frente do documento para a câmera, dentro da moldura.' : 'Coloque a frente do documento (o lado da sua foto) dentro da moldura, bem iluminada.'} />
        </>)}

        {etapa === 'verso' && (<>
          <Icone nome="documento" className="h-24 w-24 text-noite" />
          <h1 className="text-5xl font-extrabold text-noite">Agora, o VERSO do documento</h1>
          <Scanner key="verso" lado="verso" onFoto={aoVerso} onPular={() => aoVerso(null)} rotuloPular="Meu documento não tem verso"
            dica={assistido ? 'Atendente: vire o documento e aponte o verso para a câmera.' : 'Vire o documento e coloque o verso dentro da moldura.'} />
        </>)}

        {etapa === 'selfie' && (<>
          <Icone nome="pessoa" className="h-24 w-24 text-noite" />
          <h1 className="text-5xl font-extrabold text-noite">Agora, o seu rosto</h1>
          <Camera frente onFoto={(foto) => { setSelfie(foto); setEtapa('virar'); }} />
        </>)}

        {etapa === 'virar' && (<>
          <Icone nome="pessoa" className="h-24 w-24 text-noite" />
          <h1 className="text-center text-5xl font-extrabold text-noite">Mais uma foto, de lado</h1>
          <Movimento Botao={Grande} onFoto={(m) => { if (m && m.url) URL.revokeObjectURL(m.url); processar(selfie, frente, verso, m); }} />
        </>)}

        {etapa === 'ler' && (<>
          <Icone nome="engrenagem" className="h-32 w-32 animate-spin text-latao" />
          <h1 className="text-5xl font-extrabold text-noite">Lendo seus dados…</h1>
          <p className="text-3xl">Isso leva alguns segundos. Na primeira vez do dia pode levar até um minuto.</p>
        </>)}

        {etapa === 'falha' && (<>
          <Svg nome="alerta" className="h-28 w-28 text-amber-600" />
          <h1 className="text-center text-5xl font-extrabold text-noite">Não conseguimos ler o documento</h1>
          <p className="text-center text-2xl">{falha}</p>
          <Grande cor="latao" onClick={() => { setFrente(null); setVerso(null); setSelfie(null); setMovimento(null); setEtapa('frente'); }}><Svg nome="refazer" className="h-10 w-10" />Fotografar o documento de novo</Grande>
          {frente && <Grande cor="claro" onClick={() => processar(selfie, frente, verso)}>Tentar de novo com as mesmas fotos</Grande>}
          <Grande cor="claro" onClick={() => { frente ? digitarFaltantes([], frente, verso) : (setManual(true), setDados(VAZIO), setMotivos([]), setEtapa('conferir')); }}>Digitar meus dados</Grande>
        </>)}

        {etapa === 'conferir' && (
          <Conferir dados={dados} setDados={setDados} fotos={fotosUrl} manual={manual} faltou={faltou} revisar={revisar} erro={erro} ocupado={ocupado} aoEnviar={enviar} />
        )}

        {etapa === 'fim' && (<>
          <Icone nome="chaves" className="h-40 w-40 text-latao" />
          {confirmada ? (<>
            <h1 className="text-center text-5xl font-extrabold text-noite">Check-in confirmado!</h1>
            <p className="text-center text-3xl leading-snug">A recepção confirmou seus dados. Vá até o balcão para retirar a sua chave.</p>
          </>) : (<>
            <h1 className="text-center text-5xl font-extrabold text-noite">Check-in enviado!</h1>
            <p className="text-center text-3xl leading-snug">Vá até o balcão da recepção. Um atendente vai {(revisar || manual) ? 'conferir seus dados com atenção e ' : 'confirmar seus dados e '}entregar a sua chave.</p>
            <p role="status" className="rounded-full bg-amber-100 px-6 py-3 text-xl font-bold text-amber-950">Aguardando a confirmação da recepção…</p>
          </>)}
          <Grande onClick={recomecar}>Terminar</Grande>
        </>)}
      </main>

      <button onClick={() => setAjuda(true)} className={`flex items-center gap-3 rounded-full bg-latao px-8 py-5 text-2xl font-extrabold text-noite shadow-xl ${etapa === 'conferir' ? 'mx-auto mb-8 mt-2' : 'fixed bottom-6 right-6'}`}>
        <Icone nome="sino" className="h-10 w-10" />Preciso de ajuda
      </button>
      {ajuda && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-10 flex items-center justify-center bg-noite/80 p-6">
          <div className="flex max-w-2xl flex-col items-center gap-6 rounded-3xl bg-marmore p-10 text-center">
            <Icone nome="sino" className="h-24 w-24 text-latao" />
            <h2 className="text-4xl font-extrabold text-noite">Precisa de ajuda?</h2>
            <p className="text-2xl">Procure um atendente no balcão da recepção. Ele pode fazer o atendimento com você, apontando o seu documento para a câmera.</p>
            <Grande cor="latao" onClick={() => { setAssistido(true); setAjuda(false); setEtapa('consent'); }}>Atendimento com o atendente</Grande>
            <Grande cor="claro" onClick={() => setAjuda(false)}>Continuar sozinho</Grande>
          </div>
        </div>
      )}
    </div>
  );
}
