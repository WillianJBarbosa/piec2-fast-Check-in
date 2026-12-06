import { useEffect, useRef, useState } from 'react';
import { api, data as dt } from './api';
import * as I from './icons.jsx';
import { Botao, Erro, Rotulo, campo, cartao } from './ui.jsx';
import {
  SEXOS,
  baseParaApi, baseVazia, detalhesParaApi, erroHospedagem, erroPerfil, gerarFicticia, hospedagemDeFicha,
  perfilDeApi, perfilParaApi, perfilVazio,
} from './fnrh.js';

/*
  Formulário da ficha FNRH completa. Dois usos:
   - nova ficha: cadastra estadia (ou usa uma existente), hóspede (com consentimento) e a FNRH, na ordem;
   - completar: o hóspede e a ficha já existem (por exemplo, vieram do totem); só preenche o que a ficha oficial pede a mais.
  A residência do hóspede é só o CEP e da hospedagem só o apartamento. Ao salvar, a tela de fichas oferece
  imprimir a ficha (aoFechar recebe o id dela). O botão "Preencher com dados fictícios" monta uma ficha inventada.
*/

const nomeEstadia = (s, hoteis) => `${hoteis.find((h) => h.id === s.hotelId)?.name ?? 'Hotel'} · ${dt(s.arrivalDate)} a ${dt(s.departureDate)}`;

const Fnrh = () => (
  <span title="Exigido pela FNRH oficial" className="ml-1.5 rounded bg-ouro/20 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wide text-ouro-escuro">FNRH</span>
);

function Secao({ t, sub, children }) {
  return (
    <section className="grid gap-4 md:grid-cols-2">
      <div className="md:col-span-2">
        <h3 className="font-titulo text-base font-extrabold text-ardosia-escuro">{t}</h3>
        {sub && <p className="mt-0.5 text-sm text-ardosia/70">{sub}</p>}
      </div>
      {children}
    </section>
  );
}

function Lugar({ t, fnrh, valor, aoMudar }) {
  const set = (k) => (e) => aoMudar({ ...valor, [k]: e.target.value });
  return (
    <div className="md:col-span-2">
      <p className="mb-1.5 text-sm font-medium text-ardosia-escuro">{t}{fnrh && <Fnrh />}</p>
      <div className="grid gap-3 sm:grid-cols-[1fr_6rem_1.4fr]">
        <input aria-label={`${t}: país`} placeholder="País" maxLength={60} value={valor.country} onChange={set('country')} className={campo} />
        <input aria-label={`${t}: estado (UF)`} placeholder="UF" maxLength={60} value={valor.state} onChange={set('state')} className={campo} />
        <input aria-label={`${t}: cidade`} placeholder="Cidade" maxLength={80} value={valor.city} onChange={set('city')} className={campo} />
      </div>
    </div>
  );
}

// Ao completar uma ficha que já existe, o botão de dados fictícios só preenche o que está vazio (nunca apaga o que a recepção digitou).
const mesclarVazios = (atual, novo) => {
  if (novo && typeof novo === 'object') return Object.fromEntries(Object.keys(novo).map((k) => [k, mesclarVazios(atual?.[k], novo[k])]));
  return atual === '' || atual == null ? novo : atual;
};

export default function FichaCompleta({ dados, recarregar, aoFechar, existente }) {
  const completando = Boolean(existente);
  const hospede = existente?.hospede;
  const ficha = existente?.ficha;
  const enviada = ficha?.pmsStatus === 'SENT';

  const [base, setBase] = useState(baseVazia);
  const [perfil, setPerfil] = useState(() => ({ ...perfilVazio(), nationality: completando ? '' : 'Brasileira' }));
  const [hospedagem, setHospedagem] = useState(() => hospedagemDeFicha(ficha));
  const [estadiaId, setEstadiaId] = useState('');
  const [hotelId, setHotelId] = useState('');
  const [chegada, setChegada] = useState('');
  const [saida, setSaida] = useState('');
  const [consent, setConsent] = useState(false);
  const [erro, setErro] = useState('');
  const [aviso, setAviso] = useState('');
  const [ocupado, setOcupado] = useState(false);
  const [carregando, setCarregando] = useState(completando);
  const [semPerfil, setSemPerfil] = useState(false); // não conseguiu abrir o perfil: salvar apagaria dados, então fica bloqueado
  const criados = useRef({}); // o que já foi criado numa tentativa que falhou no meio: não duplica ao tentar de novo
  const topo = useRef(null);

  useEffect(() => { topo.current?.scrollIntoView?.({ behavior: 'smooth', block: 'start' }); }, []);

  // Ao completar, traz o perfil completo (sem máscara) para a recepção editar. Cada abertura é registrada na auditoria.
  useEffect(() => {
    if (!completando) return undefined;
    let vivo = true;
    api(`/guests/${hospede.id}/profile`)
      .then((p) => { if (vivo) setPerfil(perfilDeApi(p)); })
      .catch((e) => { if (vivo) { setSemPerfil(true); setErro(`Não consegui abrir os dados do hóspede: ${e.message}`); } })
      .finally(() => { if (vivo) setCarregando(false); });
    return () => { vivo = false; };
  }, [completando, hospede?.id]);

  const setB = (k) => (e) => setBase({ ...base, [k]: e.target.value });
  const setP = (k) => (e) => setPerfil({ ...perfil, [k]: e.target.value });
  const setH = (k) => (e) => setHospedagem({ ...hospedagem, [k]: e.target.value });
  const setL = (k) => (v) => setPerfil({ ...perfil, [k]: v });

  const preencherFicticio = () => {
    const f = gerarFicticia();
    if (completando) {
      setPerfil(mesclarVazios(perfil, f.perfil));
      setHospedagem(mesclarVazios(hospedagem, f.hospedagem));
      setAviso('Campos vazios preenchidos com dados fictícios. Confira e salve.');
      return;
    }
    setBase(f.base);
    setPerfil(f.perfil);
    setHospedagem(f.hospedagem);
    setChegada(f.chegada);
    setSaida(f.saida);
    if (!estadiaId && !hotelId && dados.hotels[0]) setHotelId(dados.hotels[0].id);
    setAviso('Dados fictícios preenchidos. Confira, marque a autorização do hóspede e salve.');
  };

  const erroNova = () => {
    if (!estadiaId) {
      if (!hotelId) return 'Escolha o hotel da estadia.';
      if (!chegada || !saida) return 'Informe a chegada e a saída.';
      if (saida <= chegada) return 'A saída deve ser depois da chegada.';
    }
    if (String(base.cpf).replace(/\D/g, '').length !== 11) return 'O CPF deve ter 11 dígitos.';
    if (!consent) return 'Marque a autorização do hóspede para usar os dados no check-in.';
    return '';
  };

  const salvar = async (e) => {
    e.preventDefault();
    setErro(''); setAviso('');
    const msg = erroPerfil(perfil) || erroHospedagem(hospedagem) || (completando ? '' : erroNova());
    if (msg) { setErro(msg); return; }
    setOcupado(true);
    let criada = null;
    try {
      if (completando) {
        // Primeiro a hospedagem: se a ficha já foi enviada ao PMS a API recusa (409) e nada chega a mudar.
        await api(`/fnrh-registrations/${ficha.id}/details`, { method: 'PUT', body: detalhesParaApi(hospedagem) });
        await api(`/guests/${hospede.id}/profile`, { method: 'PUT', body: perfilParaApi(perfil) });
      } else {
        const c = criados.current;
        if (!c.stayId) {
          c.stayId = estadiaId || (await api('/stays', { method: 'POST', body: { hotelId, arrivalDate: chegada, departureDate: saida } })).id;
        }
        if (!c.guestId) {
          c.guestId = (await api('/guests', { method: 'POST', body: { ...baseParaApi(base), consentAccepted: consent, profile: perfilParaApi(perfil) } })).id;
        }
        criada = await api('/fnrh-registrations', { method: 'POST', body: { stayId: c.stayId, guestId: c.guestId, details: detalhesParaApi(hospedagem) } });
        criados.current = {};
      }
      await recarregar();
      aoFechar(completando ? 'Dados da ficha salvos.' : 'Ficha criada e salva no sistema. Confira os dados e confirme quando estiver tudo certo.', completando ? ficha.id : criada?.id);
    } catch (err) {
      const c = criados.current;
      const jaCriou = [c.stayId && !estadiaId ? 'a estadia' : null, c.guestId ? 'o hóspede' : null].filter(Boolean);
      setErro(err.message + (jaCriou.length ? ` Já foi criado: ${jaCriou.join(' e ')}; ao salvar de novo eles são reaproveitados.` : ''));
      if (jaCriou.length) recarregar();
    } finally {
      setOcupado(false);
    }
  };

  const bloqueado = enviada || carregando || semPerfil;
  return (
    <form ref={topo} onSubmit={salvar} aria-label={completando ? 'Completar ficha FNRH' : 'Nova ficha FNRH completa'} className={`mb-6 grid gap-7 ${cartao}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-titulo text-xl font-extrabold text-ardosia-escuro">{completando ? 'Completar a ficha FNRH' : 'Nova ficha FNRH completa'}</h2>
          <p className="mt-1 max-w-2xl text-sm text-ardosia/80">
            A ficha oficial do MTur pede mais dados do que o check-in do totem coleta. Os campos <Fnrh /> são os exigidos por ela: o sistema não os obriga
            (para não travar o check-in), mas a ficha aparece como incompleta na lista enquanto faltarem.
          </p>
        </div>
        <Botao type="button" cor="claro" onClick={preencherFicticio} disabled={ocupado || bloqueado}>
          <I.Atualizar className="h-4 w-4" />Preencher com dados fictícios
        </Botao>
      </div>

      {aviso && <p role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{aviso}</p>}
      {enviada && <p role="status" className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-800">Esta ficha já foi enviada ao PMS e não pode mais ser alterada.</p>}
      {carregando && <p role="status" className="text-sm text-ardosia/70">Abrindo os dados do hóspede…</p>}

      <fieldset disabled={bloqueado} className="m-0 grid min-w-0 gap-7 border-0 p-0">
        {completando ? (
          <Secao t="Hóspede e estadia" sub="Nome, CPF e documento não mudam por aqui. Para corrigi-los, use a tela Hóspedes.">
            <p className="md:col-span-2 text-sm text-ardosia-escuro">
              <span className="font-semibold">{hospede.fullName}</span> · CPF {hospede.cpfMasked} · {hospede.documentType} {hospede.documentNumberMasked}
              <br />
              <span className="text-ardosia/70">{nomeEstadia(dados.stays.find((s) => s.id === ficha.stayId) ?? {}, dados.hotels)}</span>
            </p>
            <Rotulo t="Órgão expedidor do documento">
              <input maxLength={30} value={perfil.documentIssuer} onChange={setP('documentIssuer')} placeholder="Ex.: SSP/SP" className={campo} />
            </Rotulo>
          </Secao>
        ) : (
          <>
            <Secao t="Estadia">
              <Rotulo t="Estadia">
                <select value={estadiaId} onChange={(e) => setEstadiaId(e.target.value)} className={campo}>
                  <option value="">Nova estadia (informe as datas)</option>
                  {dados.stays.map((s) => <option key={s.id} value={s.id}>{nomeEstadia(s, dados.hotels)}</option>)}
                </select>
              </Rotulo>
              {!estadiaId && (
                <>
                  <Rotulo t="Hotel">
                    <select value={hotelId} onChange={(e) => setHotelId(e.target.value)} className={campo}>
                      <option value="">Selecione</option>
                      {dados.hotels.map((h) => <option key={h.id} value={h.id}>{h.name}</option>)}
                    </select>
                  </Rotulo>
                  <Rotulo t={<>Chegada<Fnrh /></>}><input type="date" value={chegada} onChange={(e) => setChegada(e.target.value)} className={campo} /></Rotulo>
                  <Rotulo t={<>Saída<Fnrh /></>}><input type="date" value={saida} onChange={(e) => setSaida(e.target.value)} className={campo} /></Rotulo>
                </>
              )}
            </Secao>

            <Secao t="Hóspede" sub="Dados do documento. Ficam cifrados no banco.">
              <Rotulo t={<>Nome completo<Fnrh /></>}><input required maxLength={200} value={base.fullName} onChange={setB('fullName')} className={campo} /></Rotulo>
              <Rotulo t={<>CPF (11 dígitos)<Fnrh /></>}><input required inputMode="numeric" value={base.cpf} onChange={setB('cpf')} className={campo} /></Rotulo>
              <Rotulo t={<>Data de nascimento<Fnrh /></>}><input required type="date" value={base.dateOfBirth} onChange={setB('dateOfBirth')} className={campo} /></Rotulo>
              <Rotulo t="Tipo de documento">
                <select value={base.documentType} onChange={setB('documentType')} className={campo}><option>RG</option><option>CNH</option></select>
              </Rotulo>
              <Rotulo t={<>Número do documento<Fnrh /></>}><input required maxLength={30} value={base.documentNumber} onChange={setB('documentNumber')} className={campo} /></Rotulo>
              <Rotulo t="Órgão expedidor do documento"><input maxLength={30} value={perfil.documentIssuer} onChange={setP('documentIssuer')} placeholder="Ex.: SSP/SP" className={campo} /></Rotulo>
            </Secao>
          </>
        )}

        <Secao t="Dados pessoais da ficha">
          <Rotulo t={<>Sexo<Fnrh /></>}>
            <select value={perfil.sex} onChange={setP('sex')} className={campo}>
              <option value="">Selecione</option>
              {SEXOS.map(([v, nome]) => <option key={v} value={v}>{nome}</option>)}
            </select>
          </Rotulo>
          <Rotulo t={<>Nacionalidade<Fnrh /></>}><input maxLength={60} value={perfil.nationality} onChange={setP('nationality')} className={campo} /></Rotulo>
          <Rotulo t="E-mail"><input type="email" maxLength={120} value={perfil.email} onChange={setP('email')} className={campo} /></Rotulo>
          <Rotulo t="Telefone"><input type="tel" maxLength={20} value={perfil.phone} onChange={setP('phone')} className={campo} /></Rotulo>
        </Secao>

        <Secao t="Residência, procedência e destino" sub="A residência do hóspede é só o CEP. Procedência e destino: de onde ele vem e para onde vai depois da hospedagem.">
          <Rotulo t={<>CEP da residência<Fnrh /></>}>
            <input inputMode="numeric" maxLength={9} value={perfil.postalCode} onChange={setP('postalCode')} placeholder="Ex.: 13000-000" className={campo} />
          </Rotulo>
          <span className="hidden md:block" aria-hidden="true" />
          <Lugar t="Procedência" fnrh valor={perfil.origin} aoMudar={setL('origin')} />
          <Lugar t="Destino" fnrh valor={perfil.destination} aoMudar={setL('destination')} />
        </Secao>

        <Secao t="Hospedagem">
          <Rotulo t={<>Apartamento<Fnrh /></>}><input maxLength={20} value={hospedagem.unitNumber} onChange={setH('unitNumber')} placeholder="Ex.: 305" className={campo} /></Rotulo>
        </Secao>

        {!completando && (
          <label className="flex items-start gap-2 text-sm text-ardosia-escuro">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1 h-4 w-4 accent-ouro" />
            O hóspede autorizou o uso dos dados para o check-in (obrigatório).
          </label>
        )}
      </fieldset>

      <div>
        <Erro m={erro} />
        <div className="flex flex-wrap gap-3">
          {!enviada && <Botao disabled={ocupado || bloqueado}>{completando ? 'Salvar dados da ficha' : 'Salvar ficha'}</Botao>}
          <Botao type="button" cor="claro" disabled={ocupado} onClick={() => aoFechar()}>{enviada || semPerfil ? 'Fechar' : 'Cancelar'}</Botao>
        </div>
      </div>
    </form>
  );
}
