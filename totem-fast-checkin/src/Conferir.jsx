import { useState } from 'react';
import { Svg } from './Icone';
import { cpfValido, dataParaIso, formatarCpf, formatarData, idade, mascaraData, soDigitos } from './imagem';
import { Aviso, Botao, Janela, Tela } from './ui';

const campo = 'w-full rounded-xl border-4 border-vinho/20 bg-white px-5 py-4 font-titulo text-3xl font-bold text-tinta outline-none focus:border-vinho';

/* Um dado em destaque: valor grande, situação (Lido / Confira / Não lido) e botão para corrigir. */
function Dado({ rotulo, valor, extra, vazio, confira, aberto, aoAbrir, aoFechar, children }) {
  const faltando = !valor;
  const alerta = faltando || confira;
  return (
    <section className={`rounded-2xl border-4 p-5 shadow-cartao ${alerta ? 'border-amber-400 bg-amber-50' : 'border-transparent bg-white'}`}>
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg font-bold uppercase tracking-wide text-tinta/70">{rotulo}</h2>
        <span className={`flex items-center gap-2 rounded-full px-4 py-1 text-lg font-bold ${alerta ? 'bg-amber-200 text-amber-950' : 'bg-emerald-100 text-emerald-900'}`}>
          {alerta ? <Svg nome="alerta" className="h-5 w-5" /> : <Svg nome="check" className="h-5 w-5" />}{faltando ? 'Não lido' : confira ? 'Confira' : 'Lido'}
        </span>
      </div>
      {aberto ? (
        <div className="mt-3 grid gap-3">{children}<Botao cor="ouro" onClick={aoFechar}><Svg nome="check" className="h-7 w-7" />Pronto</Botao></div>
      ) : (
        <div className="mt-2 flex items-center justify-between gap-4">
          <div className="min-w-0">
            <p className={`break-words font-titulo font-extrabold text-vinho-escuro ${(valor ?? '').length > 22 ? 'text-xl sm:text-3xl' : 'text-2xl sm:text-4xl'}`}>{valor || vazio}</p>
            {extra && <p className="mt-1 text-2xl font-semibold text-tinta/70">{extra}</p>}
          </div>
          <button type="button" onClick={aoAbrir} className="shrink-0 rounded-xl border-4 border-vinho bg-white px-6 py-3 font-titulo text-2xl font-extrabold text-vinho active:bg-vinho/10 max-sm:px-4 max-sm:py-2 max-sm:text-xl">Corrigir</button>
        </div>
      )}
    </section>
  );
}

/* Data de nascimento digitada como 01/02/1990 (mais fácil no toque do que o calendário do navegador). */
function CampoData({ valor, aoMudar }) {
  const [texto, setTexto] = useState(formatarData(valor));
  const invalido = texto.length === 10 && !dataParaIso(texto);
  return (
    <>
      <input inputMode="numeric" autoComplete="off" autoFocus value={texto} placeholder="dd/mm/aaaa" aria-label="Data de nascimento" aria-invalid={invalido}
        onChange={(e) => { const t = mascaraData(e.target.value); setTexto(t); aoMudar(dataParaIso(t)); }} className={campo} />
      {invalido && <p role="alert" className="text-xl font-bold text-red-800">Essa data não existe. Confira o dia, o mês e o ano.</p>}
    </>
  );
}

/*
 * Conferência dos dados: o documento fotografado ao lado (toque para ampliar), cada dado em um cartão
 * grande e legível, com formatação (CPF, data) e a situação de cada um.
 */
export function Conferir({ dados, setDados, fotos, manual, faltou = [], revisar, erro, ocupado, aoEnviar }) {
  // Documento lido pela metade: o que veio lido fica fechado (com "Corrigir") e só o que falta já abre para digitar.
  const [parcial] = useState(() => manual && !!(dados.fullName || dados.cpf || dados.dateOfBirth || dados.documentNumber));
  const [abertos, setAbertos] = useState(() => (parcial
    ? { nome: !dados.fullName, cpf: soDigitos(dados.cpf).length !== 11, nasc: !dados.dateOfBirth, doc: !dados.documentNumber }
    : {}));
  const [ampliada, setAmpliada] = useState(null);
  const abrir = (k, v) => setAbertos({ ...abertos, [k]: v });
  const aberto = (k) => (manual && !parcial) || abertos[k];
  const set = (k) => (e) => setDados({ ...dados, [k]: e.target.value });
  const anos = idade(dados.dateOfBirth);
  const cpfOk = soDigitos(dados.cpf).length === 11;
  const completo = dados.fullName && cpfOk && dados.dateOfBirth && dados.documentNumber;
  const fechar = (k) => ({ aberto: aberto(k), aoAbrir: () => abrir(k, true), aoFechar: () => abrir(k, false) });

  return (
    <Tela titulo="Confira seus dados"
      aviso={erro ? <Aviso tom="erro">{erro}</Aviso> : null}
      acoes={<Botao cor="ouro" disabled={ocupado || !completo} onClick={aoEnviar}><Svg nome="check" className="h-9 w-9" />{ocupado ? 'Enviando…' : 'Está tudo certo'}</Botao>}>
      {(manual || revisar) && (
        <Aviso>
          {manual ? (faltou.length ? (parcial ? `Não conseguimos ler: ${faltou.join(', ')}. O resto foi lido: confira e digite só o que falta, olhando o documento ao lado. A recepção vai conferir.` : `Não conseguimos ler: ${faltou.join(', ')}. Digite seus dados olhando o documento ao lado. A recepção vai conferir.`) : 'Digite seus dados com atenção. A recepção vai conferir com o seu documento.') : 'Alguns dados podem não ter ficado claros. Compare com o seu documento ao lado e corrija o que estiver errado. A recepção também vai conferir.'}
        </Aviso>
      )}

      <div className={`grid w-full grid-cols-1 gap-5 ${fotos?.frente ? 'lg:grid-cols-[2fr_3fr]' : ''}`}>
        {fotos?.frente && (
          <div className="flex flex-col gap-3">
            <p className="text-lg font-bold uppercase tracking-wide text-tinta/70">Seu documento (toque para ampliar)</p>
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-1">
              {[['Frente', fotos.frente], fotos.verso && ['Verso', fotos.verso]].filter(Boolean).map(([nome, url]) => (
                <button type="button" key={nome} onClick={() => setAmpliada({ nome, url })} className="overflow-hidden rounded-2xl border-4 border-vinho/20 bg-white text-left shadow-cartao active:border-vinho">
                  <img src={url} alt={`${nome} do documento`} className="w-full" />
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="grid min-w-0 grid-cols-1 content-start gap-4">
          <Dado rotulo="Nome completo" valor={dados.fullName} vazio="—" {...fechar('nome')}>
            <input value={dados.fullName} onChange={set('fullName')} className={campo} autoFocus autoComplete="off" aria-label="Nome completo" />
          </Dado>
          <Dado rotulo="CPF" valor={formatarCpf(dados.cpf)} vazio="—" confira={!!dados.cpf && !cpfValido(dados.cpf)} {...fechar('cpf')}>
            <input inputMode="numeric" autoComplete="off" value={formatarCpf(dados.cpf)} onChange={(e) => setDados({ ...dados, cpf: soDigitos(e.target.value).slice(0, 11) })} className={campo} placeholder="000.000.000-00" aria-label="CPF" autoFocus />
          </Dado>
          <Dado rotulo="Data de nascimento" valor={formatarData(dados.dateOfBirth)} extra={anos !== null && dados.dateOfBirth ? `${anos} anos` : null} vazio="—" {...fechar('nasc')}>
            <CampoData valor={dados.dateOfBirth} aoMudar={(iso) => setDados({ ...dados, dateOfBirth: iso })} />
          </Dado>
          <Dado rotulo="Documento" valor={dados.documentNumber && `${dados.documentType} ${dados.documentNumber}`} vazio="—" {...fechar('doc')}>
            <div className="grid grid-cols-2 gap-3" role="group" aria-label="Tipo do documento">
              {['RG', 'CNH'].map((t) => (
                <button type="button" key={t} aria-pressed={dados.documentType === t} onClick={() => setDados({ ...dados, documentType: t })}
                  className={`min-h-16 rounded-xl border-4 font-titulo text-3xl font-extrabold ${dados.documentType === t ? 'border-vinho bg-vinho text-creme' : 'border-vinho/20 bg-white text-vinho'}`}>{t}</button>
              ))}
            </div>
            <input value={dados.documentNumber} onChange={set('documentNumber')} className={campo} placeholder="Número do documento" aria-label="Número do documento" autoComplete="off" />
          </Dado>
        </div>
      </div>

      {ampliada && (
        <Janela rotulo={`${ampliada.nome} do documento`} aoFechar={() => setAmpliada(null)} escura largo>
          <div className="flex flex-col items-center gap-4">
            <img src={ampliada.url} alt={`${ampliada.nome} do documento`} className="max-h-[78vh] max-w-full rounded-xl" />
            <Botao cor="ouro" onClick={() => setAmpliada(null)}>Fechar</Botao>
          </div>
        </Janela>
      )}
    </Tela>
  );
}
