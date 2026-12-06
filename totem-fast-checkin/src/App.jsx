import { useEffect, useRef, useState } from 'react';
import { api, enviarDocumento, paraBase64, resumoDaFalhaDoRosto } from './api';
import { Icone, Svg } from './Icone';
import { Scanner } from './Scanner';
import { Rosto } from './Rosto';
import { Conferir } from './Conferir';
import { Movimento } from './Movimento';
import { juntarFrenteEVerso } from './imagem';
import { Aviso, Botao, BotaoAjuda, Janela, Logo, Tela, Topo } from './ui';

const PASSOS = [['consent', 'Autorização'], ['noites', 'Estadia'], ['frente', 'Frente'], ['verso', 'Verso'], ['selfie', 'Seu rosto'], ['conferir', 'Conferir'], ['fim', 'Pronto']];
const dia = (n) => new Date(Date.now() + n * 864e5).toLocaleDateString('sv-SE');
const dataBr = (n) => new Date(Date.now() + n * 864e5).toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' });
const VAZIO = { fullName: '', cpf: '', dateOfBirth: '', documentType: 'RG', documentNumber: '' };
const MAX_NOITES = 30;
const AVISO_EM = 60000;  // sem toque por 60 s: pergunta se ainda está aí
const AVISO_SEG = 30;    // e recomeça 30 s depois (90 s no total)
const ESPERA_ENTRE_TENTATIVAS_ROSTO = [8000, 25000]; // pausa antes da 2ª e da 3ª tentativa da comparação do rosto
// Com o aceite de biometria, a leitura do documento começa logo depois da foto do verso e roda enquanto o hóspede tira as
// fotos do rosto. Se o hóspede desistir nessa etapa, a ficha pendente já existe (a recepção vê "Sem comparação"). Para só
// ler depois de todas as fotos, defina VITE_LEITURA_ANTECIPADA=0 no .env do totem.
const LEITURA_ANTECIPADA = import.meta.env.VITE_LEITURA_ANTECIPADA !== '0';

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
  const [rostoFalha, setRostoFalha] = useState(''); // motivo, quando a comparação do rosto não deu (a recepção confere pessoalmente)
  const rosto = useRef(null); // comparação do rosto em andamento (roda enquanto o hóspede confere os dados)
  const estadia = useRef(null); // promessa do id da estadia: criada uma vez só, mesmo que duas leituras peçam ao mesmo tempo
  const leitura = useRef(null); // leitura do documento (OCR) já iniciada enquanto o hóspede tira as fotos do rosto
  const [aviso, setAviso] = useState(null); // segundos que faltam para o totem recomeçar (null = sem aviso)
  const execucao = useRef(0);
  const rearmar = useRef(() => {});

  const soltarFotos = () => { if (urls.current) { Object.values(urls.current).forEach((u) => u && URL.revokeObjectURL(u)); urls.current = null; } setFotosUrl(null); };
  const recomecar = () => { soltarFotos(); execucao.current++; setFaceOk(false); setFnrhId(null); setConfirmada(false); setEtapa('inicio'); setAceito(false); setFrente(null); setVerso(null); setSelfie(null); setMovimento(null); setDados(VAZIO); setMotivos([]); setNoites(1); setErro(''); setAjuda(false); setAssistido(false); estadia.current = null; leitura.current = null; setGuestId(null); setOriginal(''); setManual(false); setRevisar(false); setFalha(''); setFaltou([]); setAviso(null); rosto.current = null; setRostoFalha(''); };

  // Na conferência, o hóspede viu que a leitura saiu errada e quer refazer tudo: volta às fotos do documento, sem repetir o aceite
  // nem as noites (a estadia criada é reaproveitada). As fotos e o que foi lido são descartados da memória. A ficha pendente que a
  // leitura anterior gravou fica na API, como quando o totem volta ao início sem concluir: o totem não tem permissão de apagá-la.
  const lerDeNovo = () => {
    soltarFotos(); execucao.current++; rosto.current = null; leitura.current = null;
    setFrente(null); setVerso(null); setSelfie(null); setMovimento(null);
    setDados(VAZIO); setOriginal(''); setMotivos([]); setRevisar(false); setManual(false); setFaltou([]); setErro(''); setFalha('');
    setGuestId(null); setFnrhId(null); setConfirmada(false); setRostoFalha('');
    setEtapa('frente');
  };

  // Sem toque por 60 s: avisa ("Você ainda está aí?") e, 30 s depois, volta ao início e apaga fotos e dados da memória.
  // Não conta enquanto o sistema lê o documento ('ler') nem na tela final, que tem tempo próprio.
  useEffect(() => {
    if (etapa === 'inicio' || etapa === 'ler' || etapa === 'fim') { setAviso(null); return; }
    let espera, contagem, avisando = false;
    const armar = () => {
      clearTimeout(espera); clearInterval(contagem); avisando = false; setAviso(null);
      espera = setTimeout(() => {
        avisando = true;
        let s = AVISO_SEG;
        setAviso(s);
        contagem = setInterval(() => { s -= 1; if (s <= 0) { clearInterval(contagem); recomecar(); } else setAviso(s); }, 1000);
      }, AVISO_EM);
    };
    // Com o aviso aberto, só os botões dele valem (um toque qualquer não fecha o aviso antes do clique).
    const mexeu = () => { if (!avisando) armar(); };
    rearmar.current = armar;
    armar();
    addEventListener('pointerdown', mexeu); addEventListener('keydown', mexeu);
    return () => { clearTimeout(espera); clearInterval(contagem); removeEventListener('pointerdown', mexeu); removeEventListener('keydown', mexeu); };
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
  // Com o aceite, a leitura do documento começa já aqui e roda enquanto o hóspede tira as fotos do rosto: quando
  // chega a hora de ler, o resultado costuma estar pronto (a leitura é a parte mais demorada do check-in).
  const aoVerso = (foto) => {
    setVerso(foto);
    if (!faceOk) { processar(null, frente, foto); return; }
    if (LEITURA_ANTECIPADA) iniciarLeitura(frente, foto);
    setEtapa('selfie');
  };

  function garantirEstadia() {
    if (!estadia.current) {
      const criando = (async () => {
        const hoteis = await api('/hotels');
        const hotel = (hoteis.content ?? hoteis).find((h) => !import.meta.env.VITE_HOTEL_ID || h.id === import.meta.env.VITE_HOTEL_ID);
        if (!hotel) throw new Error('Nenhum hotel cadastrado neste totem.');
        const e = await api('/stays', { method: 'POST', body: { hotelId: hotel.id, arrivalDate: dia(0), departureDate: dia(noites) } });
        return e.id;
      })();
      estadia.current = criando;
      criando.catch(() => { if (estadia.current === criando) estadia.current = null; }); // se falhar, a próxima tentativa cria de novo
    }
    return estadia.current;
  }
  // Frente e verso viram uma imagem só para a leitura; a comparação do rosto usa só a frente.
  // O erro (se houver) aparece quando processar() usar a leitura; aqui só se evita o aviso de erro sem tratamento.
  function iniciarLeitura(fF, fV) {
    const promessa = (async () => {
      const sid = await garantirEstadia();
      const imagem = fV ? await juntarFrenteEVerso(fF.blob, fV.blob) : fF.blob;
      return enviarDocumento(sid, imagem);
    })();
    promessa.catch(() => {});
    leitura.current = { frente: fF, verso: fV, promessa };
    return promessa;
  }
  // A comparação facial nunca bloqueia o check-in: se não der, a recepção confere o hóspede pessoalmente.
  // Devolve '' quando o resultado já está no painel, ou o motivo (texto curto) quando não deu.
  // O serviço facial atende uma comparação por vez e põe as outras numa fila (até ~100 s); na primeira vez do dia
  // ele também carrega o modelo. Por isso o limite é grande (3 min) e, se vier "ocupado" ou "fora do ar", tenta de
  // novo mais tarde (3 vezes no total, esperando 8 s e depois 25 s). "Demorou demais" (504) e erro do serviço ou da
  // chave (502) não se repetem: mandar as fotos de novo não resolve e só aumenta a fila.
  async function compararRosto(fnrh, guest, docBlob, selfieBlob, movimentoBlob) {
    try {
      await api(`/guests/${guest}/consents`, { method: 'POST', body: { purpose: 'BIOMETRIA_FACIAL' } });
    } catch (e) {
      console.warn('[totem] consentimento facial não registrado:', e.status ?? '', e.message);
      return e.message || 'o consentimento não foi registrado';
    }
    let corpo;
    try {
      corpo = {
        documentImage: await paraBase64(docBlob), selfieImage: await paraBase64(selfieBlob),
        ...(movimentoBlob ? { movementImage: await paraBase64(movimentoBlob) } : {}),
      };
    } catch { return 'não consegui preparar as fotos'; }
    let motivo = '';
    for (let tentativa = 1; tentativa <= 3; tentativa++) {
      try {
        await api(`/fnrh-registrations/${fnrh}/face-check`, { method: 'POST', body: corpo, limite: 180000 });
        return '';
      } catch (e) {
        motivo = resumoDaFalhaDoRosto(e);
        console.warn(`[totem] comparação do rosto falhou (tentativa ${tentativa}/3):`, e.status ?? '', e.message);
        const vale = !e.demorou && [0, 429, 503].includes(e.status); // rede, ocupado ou serviço subindo (502 e 504 não melhoram repetindo)
        if (!vale || tentativa === 3) break;
        await new Promise((ok) => setTimeout(ok, ESPERA_ENTRE_TENTATIVAS_ROSTO[tentativa - 1]));
      }
    }
    return motivo || 'falha desconhecida';
  }
  // Antes de mostrar "Pronto", espera a comparação terminar (ela anda junto com a conferência dos dados, então
  // quase sempre já acabou). Espera no máximo 90 s: depois disso o resultado aparece no painel quando chegar.
  async function esperarRosto() {
    if (!rosto.current) return;
    const pendente = Symbol('pendente');
    const r = await Promise.race([rosto.current, new Promise((ok) => setTimeout(() => ok(pendente), 90000))]);
    setRostoFalha(r === pendente ? 'a comparação ainda estava em andamento' : r);
  }
  // Envia o documento: a API lê (OCR), cria o hóspede e a ficha pendente. Se faltar algum campo, nada é salvo.
  async function processar(fotoSelfie, fF = frente, fV = verso, fM = movimento) {
    const id = ++execucao.current;
    setSelfie(fotoSelfie); setMovimento(fM); setFrente(fF); setVerso(fV); setEtapa('ler'); setErro(''); setFalha('');
    try {
      // Reaproveita a leitura iniciada depois do verso, se foram as mesmas fotos; senão (fotos refeitas) lê de novo.
      const antes = leitura.current;
      leitura.current = null;
      const r = await (antes && antes.frente === fF && antes.verso === fV ? antes.promessa : iniciarLeitura(fF, fV));
      if (id !== execucao.current) return; // o totem voltou ao início enquanto lia
      const x = r.extracted;
      const d = { fullName: x.fullName, cpf: x.cpf, dateOfBirth: x.dateOfBirth, documentType: x.documentType, documentNumber: x.documentNumber };
      setDados(d); setOriginal(JSON.stringify(d)); setGuestId(r.fnrh.guestId); setFnrhId(r.fnrh.id);
      setRevisar(r.reviewRequired); setMotivos(r.reviewReasons ?? []);
      if (faceOk && fotoSelfie) rosto.current = compararRosto(r.fnrh.id, r.fnrh.guestId, fF.blob, fotoSelfie.blob, fM?.blob); // segue em segundo plano
      if (id !== execucao.current) return;
      // Miniaturas só para o hóspede comparar na conferência. Liberadas ao enviar ou ao reiniciar.
      soltarFotos();
      urls.current = { frente: URL.createObjectURL(fF.blob), verso: fV ? URL.createObjectURL(fV.blob) : null };
      setFotosUrl(urls.current);
      setFrente(null); setVerso(null); setSelfie(null); setMovimento(null); setEtapa('conferir');
    } catch (e) {
      if (id !== execucao.current) return;
      if (e.codigo === 'DOCUMENTO_INCOMPLETO') { digitarFaltantes(e.faltou, fF, fV, e.parcial); return; }
      setFalha(e.message); setEtapa('falha');
    }
  }
  // O OCR leu só parte do documento e a API não grava nada incompleto: o que foi lido já vem preenchido
  // e o hóspede digita só o que falta, vendo as fotos que acabou de tirar. Frente e selfie ficam na
  // memória para comparar o rosto no envio.
  function digitarFaltantes(campos, fF, fV, parcial = {}) {
    soltarFotos();
    urls.current = { frente: URL.createObjectURL(fF.blob), verso: fV ? URL.createObjectURL(fV.blob) : null };
    setFotosUrl(urls.current);
    const lidos = Object.fromEntries(Object.keys(VAZIO).filter((k) => typeof parcial?.[k] === 'string' && parcial[k]).map((k) => [k, parcial[k]]));
    setManual(true); setDados({ ...VAZIO, ...lidos }); setOriginal(''); setMotivos([]); setRevisar(false); setFaltou(campos ?? []);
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
        if (faceOk && selfie && frente) rosto.current = compararRosto(fr.id, g.id, frente.blob, selfie.blob, movimento?.blob);
      } else if (JSON.stringify(dados) !== original) {
        await api(`/guests/${guestId}`, { method: 'PUT', body: corpo });
      }
      await esperarRosto();
      soltarFotos(); setSelfie(null); setMovimento(null); setFrente(null); setVerso(null); setEtapa('fim');
    } catch (e) { setErro(e.message); }
    setOcupado(false);
  }

  const passos = faceOk ? PASSOS : PASSOS.filter(([id]) => id !== 'selfie');
  const idx = passos.findIndex(([id]) => id === (etapa === 'virar' ? 'selfie' : etapa === 'ler' || etapa === 'falha' ? (faceOk ? 'selfie' : 'verso') : etapa));
  const icone = (nome, cls = 'h-20 w-20') => <Icone nome={nome} className={cls} />;

  let tela;
  if (etapa === 'inicio') tela = (
    <main className="relative flex h-full flex-col overflow-hidden bg-azul-escuro text-creme">
      <img src="/img/saguao-totem.jpg" alt="" className="hero-zoom absolute inset-0 h-full w-full object-cover object-[65%_50%]" />
      <div className="absolute inset-0 bg-gradient-to-t from-azul-escuro via-azul-escuro/80 to-azul-escuro/25" />
      <div className="padrao-topo absolute inset-0" />
      <div className="relative flex items-center justify-between px-5 py-4 sm:px-8 sm:py-6">
        <Logo className="text-3xl sm:text-4xl" />
        <BotaoAjuda aoClicar={() => setAjuda(true)} />
      </div>
      <div className="relative mt-auto flex flex-col items-center gap-6 px-6 pb-10 text-center sm:gap-8 sm:pb-16">
        <div className="flex flex-col items-center gap-3">
          {icone('predio', 'h-16 w-16 text-ouro sm:h-24 sm:w-24')}
          <h1 className="font-titulo text-4xl font-extrabold leading-tight sm:text-7xl">Bem-vindo ao hotel</h1>
          <p className="max-w-2xl text-xl leading-snug text-creme/90 sm:text-3xl">Faça seu check-in aqui, em poucos minutos. Tenha em mãos seu RG ou sua CNH.</p>
        </div>
        <button type="button" onClick={() => setEtapa('consent')} className="respira flex min-h-20 items-center justify-center gap-4 rounded-full bg-ouro px-8 font-titulo text-2xl font-extrabold text-azul-escuro active:bg-ouro-claro sm:min-h-24 sm:px-16 sm:text-4xl">
          Começar o check-in<Svg nome="seta" className="h-10 w-10" />
        </button>
        <ol className="flex flex-wrap justify-center gap-x-8 gap-y-3 text-xl font-bold text-creme/90 sm:text-2xl">
          {[['documento', 'Mostre o documento'], ['pessoa', 'Confira seus dados'], ['chaves', 'Retire a chave']].map(([ic, t], i) => (
            <li key={t} className="flex items-center gap-3"><span className="flex h-11 w-11 items-center justify-center rounded-full bg-creme/15 text-ouro">{icone(ic, 'h-6 w-6')}</span>{i + 1}. {t}</li>
          ))}
        </ol>
      </div>
    </main>
  );

  else if (etapa === 'consent') tela = (
    <Tela icone={<Svg nome="cadeado" className="h-20 w-20" />} titulo="Antes de começar" voltar={recomecar}
      subtitulo="Vamos ler a frente e o verso do seu documento para fazer o seu check-in e preencher a ficha de hóspede (FNRH). Seus dados serão usados só para isso, e as fotos não ficam guardadas."
      acoes={<Botao disabled={!aceito} onClick={() => setEtapa('noites')}>Continuar<Svg nome="seta" className="h-8 w-8" /></Botao>}>
      <div className="grid w-full max-w-3xl gap-4">
        <label className={`flex cursor-pointer items-center gap-5 rounded-2xl border-4 bg-white p-6 font-titulo text-3xl font-extrabold shadow-cartao ${aceito ? 'border-azul' : 'border-azul/25'}`}>
          <input type="checkbox" checked={aceito} onChange={(e) => setAceito(e.target.checked)} className="h-12 w-12 shrink-0 accent-azul" />
          Eu concordo
        </label>
        <label className={`flex cursor-pointer items-start gap-5 rounded-2xl border-4 bg-white p-6 text-2xl font-medium shadow-cartao ${faceOk ? 'border-azul' : 'border-azul/15'}`}>
          <input type="checkbox" checked={faceOk} onChange={(e) => setFaceOk(e.target.checked)} className="mt-1 h-10 w-10 shrink-0 accent-azul" />
          <span><b>Opcional:</b> aceito que meu rosto seja comparado com a foto do documento. Se não aceitar, a recepção confere pessoalmente e nenhuma foto do seu rosto é tirada.</span>
        </label>
      </div>
    </Tela>
  );

  else if (etapa === 'noites') tela = (
    <Tela icone={icone('predio')} titulo="Quantas noites vai ficar?" voltar={() => setEtapa('consent')}
      acoes={<Botao onClick={() => setEtapa('frente')}>Continuar<Svg nome="seta" className="h-8 w-8" /></Botao>}>
      <div className="flex items-center gap-6 sm:gap-10">
        <Botao cor="claro" aria-label="Menos uma noite" disabled={noites <= 1} onClick={() => setNoites(Math.max(1, noites - 1))} className="h-20 w-20 !px-0 sm:h-24 sm:w-24"><Svg nome="menos" className="h-12 w-12" /></Botao>
        <p className="min-w-[6rem] text-center font-titulo text-8xl font-extrabold leading-none text-azul-escuro sm:min-w-[8rem] sm:text-9xl" aria-live="polite">{noites}</p>
        <Botao cor="claro" aria-label="Mais uma noite" disabled={noites >= MAX_NOITES} onClick={() => setNoites(Math.min(MAX_NOITES, noites + 1))} className="h-20 w-20 !px-0 sm:h-24 sm:w-24"><Svg nome="mais" className="h-12 w-12" /></Botao>
      </div>
      <p className="text-2xl font-bold text-tinta/70">{noites === 1 ? 'noite' : 'noites'}</p>
      <div className="grid w-full max-w-2xl grid-cols-2 gap-4">
        {[['Chegada', 'hoje', dataBr(0)], ['Saída', null, dataBr(noites)]].map(([r, extra, d]) => (
          <div key={r} className="rounded-2xl bg-white p-5 text-center shadow-cartao">
            <p className="text-lg font-bold uppercase tracking-wide text-tinta/70">{r}</p>
            <p className="font-titulo text-3xl font-extrabold capitalize text-azul-escuro">{d}</p>
            {extra && <p className="text-xl font-medium text-tinta/70">{extra}</p>}
          </div>
        ))}
      </div>
    </Tela>
  );

  else if (etapa === 'frente') tela = (
    <Scanner key="frente" lado="frente" titulo="Mostre a FRENTE do documento" onVoltar={() => { estadia.current = null; leitura.current = null; setEtapa('noites'); }} onFoto={aoFrente}
      dica={assistido ? 'Atendente: aponte a frente do documento para a câmera, dentro da moldura.' : 'Coloque a frente do documento (o lado da sua foto) dentro da moldura, bem iluminada.'} />
  );

  else if (etapa === 'verso') tela = (
    <Scanner key="verso" lado="verso" titulo="Agora, o VERSO do documento" onVoltar={() => { setFrente(null); setEtapa('frente'); }} onFoto={aoVerso} onPular={() => aoVerso(null)} rotuloPular="Meu documento não tem verso"
      dica={assistido ? 'Atendente: vire o documento e aponte o verso para a câmera.' : 'Vire o documento e coloque o verso dentro da moldura.'} />
  );

  else if (etapa === 'selfie') tela = (
    <Rosto titulo="Agora, o seu rosto" onVoltar={() => { setVerso(null); setEtapa('verso'); }} onFoto={(foto) => { setSelfie(foto); setEtapa('virar'); }} />
  );

  else if (etapa === 'virar') tela = (
    <Movimento titulo="Mais uma foto, de lado" onVoltar={() => { setSelfie(null); setEtapa('selfie'); }} onFoto={(m) => { if (m && m.url) URL.revokeObjectURL(m.url); processar(selfie, frente, verso, m); }} />
  );

  else if (etapa === 'ler') tela = (
    <Tela titulo="Lendo seus dados…" subtitulo="Isso leva alguns segundos. Na primeira vez do dia pode levar até um minuto."
      acoes={<Botao cor="claro" onClick={recomecar}>Cancelar</Botao>}>
      <span className="gira text-ouro">{icone('engrenagem', 'h-28 w-28')}</span>
      <div className="h-4 w-full max-w-xl overflow-hidden rounded-full bg-azul/15" role="progressbar" aria-label="Lendo o documento">
        <div className="corre h-full w-1/3 rounded-full bg-ouro" />
      </div>
    </Tela>
  );

  else if (etapa === 'falha') tela = (
    <Tela icone={<Svg nome="alerta" className="h-20 w-20 text-amber-600" />} titulo="Não conseguimos ler o documento"
      acoes={<>
        <Botao cor="claro" onClick={() => { frente ? digitarFaltantes([], frente, verso) : (setManual(true), setDados(VAZIO), setMotivos([]), setEtapa('conferir')); }}>Digitar meus dados</Botao>
        {frente && <Botao cor="claro" onClick={() => processar(selfie, frente, verso)}>Tentar de novo com as mesmas fotos</Botao>}
        <Botao cor="ouro" onClick={() => { setFrente(null); setVerso(null); setSelfie(null); setMovimento(null); setEtapa('frente'); }}><Svg nome="refazer" className="h-8 w-8" />Fotografar de novo</Botao>
      </>}>
      <Aviso tom="erro" className="max-w-3xl">{falha}</Aviso>
    </Tela>
  );

  else if (etapa === 'conferir') tela = (
    <Conferir dados={dados} setDados={setDados} fotos={fotosUrl} manual={manual} faltou={faltou} revisar={revisar} motivos={motivos} erro={erro} ocupado={ocupado} aoEnviar={enviar} aoLerDeNovo={lerDeNovo} />
  );

  else if (etapa === 'fim') tela = (
    <Tela acoes={<Botao onClick={recomecar}>Terminar</Botao>}>
      <span className={`flex h-36 w-36 items-center justify-center rounded-full ${confirmada ? 'bg-emerald-600 text-white' : 'bg-ouro text-azul-escuro'}`}>
        {confirmada ? <Svg nome="check" className="h-20 w-20" /> : icone('chaves', 'h-20 w-20')}
      </span>
      {confirmada ? (<>
        <h1 className="text-center font-titulo text-4xl font-extrabold text-azul-escuro sm:text-5xl">Check-in confirmado!</h1>
        <p className="max-w-3xl text-center text-2xl leading-snug sm:text-3xl">A recepção confirmou seus dados. Vá até o balcão para retirar a sua chave.</p>
      </>) : (<>
        <h1 className="text-center font-titulo text-4xl font-extrabold text-azul-escuro sm:text-5xl">Check-in enviado!</h1>
        <p className="max-w-3xl text-center text-2xl leading-snug sm:text-3xl">Vá até o balcão da recepção. Um atendente vai {(revisar || manual) ? 'conferir seus dados com atenção e ' : 'confirmar seus dados e '}entregar a sua chave.</p>
        <p role="status" className="flex items-center gap-3 rounded-full bg-amber-100 px-6 py-3 text-xl font-bold text-amber-950"><Svg nome="relogio" className="h-7 w-7" />Aguardando a confirmação da recepção…</p>
        {rostoFalha && (
          <Aviso tom="info" icone="pessoa" titulo="Não conseguimos comparar o seu rosto" className="max-w-3xl">
            Sem problema: o atendente vai conferir o seu rosto pessoalmente.
            <span className="mt-1 block text-lg text-tinta/70">Detalhe para a recepção: {rostoFalha}</span>
          </Aviso>
        )}
      </>)}
    </Tela>
  );

  return (
    <div className="flex h-dvh flex-col overflow-hidden bg-papel">
      {etapa !== 'inicio' && <Topo passos={passos} atual={idx} aoAjuda={() => setAjuda(true)} />}
      <div className="min-h-0 flex-1">{tela}</div>

      {ajuda && (
        <Janela rotulo="Ajuda" aoFechar={() => setAjuda(false)}>
          <div className="flex flex-col items-center gap-6 rounded-3xl bg-papel p-8 text-center shadow-cartao sm:p-10">
            {icone('sino', 'h-20 w-20 text-ouro-escuro')}
            <h2 className="font-titulo text-4xl font-extrabold text-azul-escuro">Precisa de ajuda?</h2>
            <p className="text-2xl leading-snug">Procure um atendente no balcão da recepção. Ele pode fazer o atendimento com você, apontando o seu documento para a câmera.</p>
            <div className="flex flex-wrap justify-center gap-3">
              <Botao cor="ouro" onClick={() => { setAssistido(true); setAjuda(false); setEtapa('consent'); }}>Atendimento com o atendente</Botao>
              <Botao cor="claro" onClick={() => setAjuda(false)}>Continuar sozinho</Botao>
            </div>
          </div>
        </Janela>
      )}

      {aviso !== null && (
        <Janela rotulo="Você ainda está aí?">
          <div className="flex flex-col items-center gap-6 rounded-3xl bg-papel p-8 text-center shadow-cartao sm:p-10">
            <span className="flex h-24 w-24 items-center justify-center rounded-full bg-azul font-titulo text-5xl font-extrabold text-creme" aria-hidden="true">{aviso}</span>
            <h2 className="font-titulo text-4xl font-extrabold text-azul-escuro">Você ainda está aí?</h2>
            <p className="text-2xl leading-snug" role="status">Por segurança, o check-in recomeça em {aviso} {aviso === 1 ? 'segundo' : 'segundos'} e os dados já preenchidos são apagados.</p>
            <div className="flex flex-wrap justify-center gap-3">
              <Botao cor="ouro" onClick={() => rearmar.current()}>Continuar de onde parei</Botao>
              <Botao cor="claro" onClick={recomecar}>Começar de novo</Botao>
            </div>
          </div>
        </Janela>
      )}
    </div>
  );
}
