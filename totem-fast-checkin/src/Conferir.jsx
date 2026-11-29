import { useState } from 'react';
import { Svg } from './Icone';
import { formatarCpf, formatarData, idade, soDigitos } from './imagem';

const Botao = ({ cor = 'noite', ...p }) => (
  <button {...p} className={`flex min-h-20 items-center justify-center gap-4 rounded-2xl px-10 text-3xl font-extrabold disabled:opacity-50 ${cor === 'noite' ? 'bg-noite text-white' : cor === 'latao' ? 'bg-latao text-noite' : 'border-4 border-noite text-noite'}`} />
);
const campo = 'w-full rounded-xl border-2 border-tinta/20 bg-white px-5 py-4 text-3xl font-bold focus:outline-4 focus:outline-latao';

/* Um dado em destaque: valor grande, situação (Lido / Confira) e botão para corrigir. */
function Dado({ rotulo, valor, extra, vazio, confira, aberto, aoAbrir, aoFechar, children }) {
  const faltando = !valor;
  const alerta = faltando || confira;
  return (
    <div className={`rounded-2xl border-4 p-5 ${alerta ? 'border-amber-400 bg-amber-50' : 'border-noite/15 bg-white'}`}>
      <div className="flex items-center justify-between gap-3">
        <p className="text-xl font-bold uppercase tracking-wide text-tinta/70">{rotulo}</p>
        <span className={`flex items-center gap-2 rounded-full px-4 py-1 text-lg font-bold ${alerta ? 'bg-amber-200 text-amber-950' : 'bg-emerald-100 text-emerald-900'}`}>
          {alerta ? <Svg nome="alerta" className="h-5 w-5" /> : <Svg nome="check" className="h-5 w-5" />}{faltando ? 'Não lido' : confira ? 'Confira' : 'Lido'}
        </span>
      </div>
      {aberto ? (
        <div className="mt-3 grid gap-3">{children}<Botao cor="latao" onClick={aoFechar}>Pronto</Botao></div>
      ) : (
        <div className="mt-2 flex items-center justify-between gap-4">
          <div className="min-w-0">
            <p className={`break-words font-extrabold text-noite ${(valor ?? '').length > 22 ? 'text-3xl' : 'text-4xl'}`}>{valor || vazio}</p>
            {extra && <p className="mt-1 text-2xl font-semibold text-tinta/70">{extra}</p>}
          </div>
          <button onClick={aoAbrir} className="shrink-0 rounded-xl border-4 border-noite px-6 py-3 text-2xl font-extrabold text-noite">Corrigir</button>
        </div>
      )}
    </div>
  );
}

/*
 * Conferência dos dados: o documento fotografado ao lado (toque para ampliar), cada dado em um cartão
 * grande e legível, com formatação (CPF, data) e a situação de cada um.
 */
export function Conferir({ dados, setDados, fotos, manual, faltou = [], revisar, erro, ocupado, aoEnviar }) {
  const [abertos, setAbertos] = useState({});
  const [ampliada, setAmpliada] = useState(null);
  const abrir = (k, v) => setAbertos({ ...abertos, [k]: v });
  const aberto = (k) => manual || abertos[k];
  const set = (k) => (e) => setDados({ ...dados, [k]: e.target.value });
  const anos = idade(dados.dateOfBirth);
  const cpfOk = soDigitos(dados.cpf).length === 11;
  const completo = dados.fullName && cpfOk && dados.dateOfBirth && dados.documentNumber;

  return (
    <div className="flex w-full flex-col gap-6">
      <h1 className="text-center text-5xl font-extrabold text-noite">Confira seus dados</h1>
      {(manual || revisar) && (
        <div role="alert" className="flex items-start gap-4 rounded-2xl bg-amber-100 p-5 text-2xl text-amber-950">
          <Svg nome="alerta" className="h-12 w-12 shrink-0" />
          <p>{manual ? (faltou.length ? `Não conseguimos ler: ${faltou.join(', ')}. Digite seus dados olhando o documento ao lado. A recepção vai conferir.` : 'Digite seus dados com atenção. A recepção vai conferir com o seu documento.') : 'Alguns dados podem não ter ficado claros. Compare com o seu documento ao lado e corrija o que estiver errado. A recepção também vai conferir.'}</p>
        </div>
      )}

      <div className={`grid gap-6 ${fotos?.frente ? 'lg:grid-cols-[2fr_3fr]' : ''}`}>
        {fotos?.frente && (
          <div className="flex flex-col gap-4">
            <p className="text-xl font-bold uppercase tracking-wide text-tinta/70">Seu documento (toque para ampliar)</p>
            {[['Frente', fotos.frente], fotos.verso && ['Verso', fotos.verso]].filter(Boolean).map(([nome, url]) => (
              <button key={nome} onClick={() => setAmpliada({ nome, url })} className="overflow-hidden rounded-2xl border-4 border-noite/20 text-left">
                <img src={url} alt={`${nome} do documento`} className="w-full" />
              </button>
            ))}
          </div>
        )}

        <div className="grid content-start gap-4">
          <Dado rotulo="Nome completo" valor={dados.fullName} vazio="—" aberto={aberto('nome')} aoAbrir={() => abrir('nome', true)} aoFechar={() => abrir('nome', false)}>
            <input value={dados.fullName} onChange={set('fullName')} className={campo} autoFocus />
          </Dado>
          <Dado rotulo="CPF" valor={formatarCpf(dados.cpf)} vazio="—" confira={!!dados.cpf && !cpfOk} aberto={aberto('cpf')} aoAbrir={() => abrir('cpf', true)} aoFechar={() => abrir('cpf', false)}>
            <input inputMode="numeric" value={formatarCpf(dados.cpf)} onChange={(e) => setDados({ ...dados, cpf: soDigitos(e.target.value).slice(0, 11) })} className={campo} placeholder="000.000.000-00" autoFocus />
          </Dado>
          <Dado rotulo="Data de nascimento" valor={formatarData(dados.dateOfBirth)} extra={anos !== null && dados.dateOfBirth ? `${anos} anos` : null} vazio="—" aberto={aberto('nasc')} aoAbrir={() => abrir('nasc', true)} aoFechar={() => abrir('nasc', false)}>
            <input type="date" value={dados.dateOfBirth} onChange={set('dateOfBirth')} className={campo} autoFocus />
          </Dado>
          <Dado rotulo="Documento" valor={dados.documentNumber && `${dados.documentType} ${dados.documentNumber}`} vazio="—" aberto={aberto('doc')} aoAbrir={() => abrir('doc', true)} aoFechar={() => abrir('doc', false)}>
            <select value={dados.documentType} onChange={set('documentType')} className={campo}><option>RG</option><option>CNH</option></select>
            <input value={dados.documentNumber} onChange={set('documentNumber')} className={campo} placeholder="Número do documento" />
          </Dado>
        </div>
      </div>

      {erro && <p role="alert" className="rounded-2xl bg-red-50 p-5 text-2xl text-red-900">{erro}</p>}
      <div className="flex justify-center">
        <Botao cor="latao" disabled={ocupado || !completo} onClick={aoEnviar}>
          <Svg nome="check" className="h-10 w-10" />{ocupado ? 'Enviando…' : 'Está tudo certo'}
        </Botao>
      </div>

      {ampliada && (
        <div role="dialog" aria-modal="true" aria-label={`${ampliada.nome} do documento`} onClick={() => setAmpliada(null)} className="fixed inset-0 z-20 flex flex-col items-center justify-center gap-4 bg-black/90 p-6">
          <img src={ampliada.url} alt={`${ampliada.nome} do documento`} className="max-h-[80vh] max-w-full rounded-xl" />
          <Botao cor="latao" onClick={() => setAmpliada(null)}>Fechar</Botao>
        </div>
      )}
    </div>
  );
}
