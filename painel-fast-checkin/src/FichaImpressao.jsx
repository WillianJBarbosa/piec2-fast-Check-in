import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { api } from './api';
import * as I from './icons.jsx';
import { Botao } from './ui.jsx';
import { SEXOS, dadosDaFolha } from './fnrh.js';
import './ficha-impressao.css';

/*
  Folha da ficha FNRH para imprimir (A4) ou salvar como PDF pelo próprio navegador (Imprimir > Salvar como PDF).
  Os dados vêm de GET /fnrh-registrations/{id}/ficha, que devolve os dados pessoais SEM máscara. Cada abertura é
  registrada na auditoria da API. Campo sem dado sai como linha em branco, para completar à mão.
  O visual da folha (classes fi-*) e a regra de impressão ficam em ficha-impressao.css: ao imprimir, só a folha sai.
*/

export const Impressora = ({ className = 'h-4 w-4' }) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={className}>
    <path d="M7 9V3h10v6" /><rect x="3" y="9" width="18" height="8" rx="2" /><path d="M7 14h10v7H7z" />
  </svg>
);

function Campo({ r, v, span }) {
  return (
    <div className="fi-campo" style={{ gridColumn: `span ${span}` }}>
      <span className="fi-rotulo">{r}</span>
      <span className="fi-valor" data-vazio={v ? undefined : 'sim'}>{v || ' '}</span>
    </div>
  );
}

function Opcoes({ r, atual, span }) {
  return (
    <div className="fi-campo" style={{ gridColumn: `span ${span}` }} role="group" aria-label={r}>
      <span className="fi-rotulo">{r}</span>
      <span className="fi-opcoes">
        {SEXOS.map(([v, nome]) => (
          <span key={v} className="fi-opcao" data-marcada={atual === v ? 'sim' : undefined}>
            <span className="fi-caixa" aria-hidden="true">{atual === v ? 'X' : ''}</span>
            {nome}<span className="fi-so-leitor">{atual === v ? ' (marcado)' : ''}</span>
          </span>
        ))}
      </span>
    </div>
  );
}

export function Folha({ ficha, emitidaEm }) {
  const d = dadosDaFolha(ficha, emitidaEm);
  return (
    <article className="fi-folha" aria-label="Ficha Nacional de Registro de Hóspedes">
      <header className="fi-cab">
        <div>
          <p className="fi-marca">FAST CHECK-IN</p>
          <h1>Ficha Nacional de Registro de Hóspedes</h1>
          <p className="fi-sub">FNRH · via do hotel</p>
        </div>
        <dl className="fi-meta">
          <div><dt>Protocolo</dt><dd>{d.protocolo}</dd></div>
          <div><dt>Emitida em</dt><dd>{d.emitidaEm}</dd></div>
          <div><dt>Situação</dt><dd>{d.situacao}</dd></div>
        </dl>
      </header>

      <section className="fi-secao">
        <h2>Hospedagem</h2>
        <div className="fi-grade">
          <Campo r="Hotel" v={d.hotel} span={6} />
          <Campo r="Chegada" v={d.chegada} span={2} />
          <Campo r="Saída" v={d.saida} span={2} />
          <Campo r="Apartamento" v={d.apartamento} span={2} />
        </div>
      </section>

      <section className="fi-secao">
        <h2>Hóspede</h2>
        <div className="fi-grade">
          <Campo r="Nome completo" v={d.nome} span={12} />
          <Campo r="CPF" v={d.cpf} span={4} />
          <Campo r="Data de nascimento" v={d.nascimento} span={3} />
          <Opcoes r="Sexo" atual={d.sexo} span={5} />
          <Campo r="Nacionalidade" v={d.nacionalidade} span={3} />
          <Campo r="Tipo de documento" v={d.tipoDocumento} span={3} />
          <Campo r="Número do documento" v={d.numeroDocumento} span={3} />
          <Campo r="Órgão expedidor" v={d.orgaoExpedidor} span={3} />
          <Campo r="E-mail" v={d.email} span={5} />
          <Campo r="Telefone" v={d.telefone} span={3} />
          <Campo r="CEP da residência" v={d.cep} span={4} />
        </div>
      </section>

      <section className="fi-secao">
        <h2>Viagem</h2>
        <div className="fi-grade">
          <Campo r="Procedência (cidade / UF / país)" v={d.procedencia} span={6} />
          <Campo r="Destino (cidade / UF / país)" v={d.destino} span={6} />
        </div>
      </section>

      <p className="fi-local">Local e data: <span className="fi-traco" /></p>
      <div className="fi-assin">
        <div className="fi-linha">Assinatura do hóspede</div>
        <div className="fi-linha">Responsável pela recepção</div>
      </div>

      <footer className="fi-rodape">
        <span>Gerada pelo Fast Check-in (projeto acadêmico). Dados tratados conforme a LGPD. Não substitui a FNRH oficial do Ministério do Turismo.</span>
        <span>{d.pms}</span>
      </footer>
    </article>
  );
}

export default function FichaImpressao({ id, aoFechar }) {
  const [ficha, setFicha] = useState(null);
  const [erro, setErro] = useState('');
  const [emitidaEm] = useState(() => new Date());

  // Enquanto a folha está aberta, o resto do painel some na impressão e a página não rola por baixo (regras em ficha-impressao.css).
  useEffect(() => {
    document.body.classList.add('imprimindo');
    return () => document.body.classList.remove('imprimindo');
  }, []);

  useEffect(() => {
    let vivo = true;
    api(`/fnrh-registrations/${id}/ficha`)
      .then((f) => { if (vivo) setFicha(f); })
      .catch((e) => { if (vivo) setErro(e.message); });
    return () => { vivo = false; };
  }, [id]);

  useEffect(() => { if (ficha) document.getElementById('fi-imprimir')?.focus(); }, [ficha]);

  useEffect(() => {
    const tecla = (e) => { if (e.key === 'Escape') aoFechar(); };
    window.addEventListener('keydown', tecla);
    return () => window.removeEventListener('keydown', tecla);
  }, [aoFechar]);

  return createPortal(
    <div className="fi-tela" role="dialog" aria-modal="true" aria-label="Ficha para impressão">
      <div className="fi-barra">
        <span className="fi-aviso">
          {ficha ? 'Confira a ficha. Em Imprimir, escolha a impressora ou “Salvar como PDF”.' : 'Abrindo a ficha…'}
        </span>
        <div className="fi-acoes">
          <Botao id="fi-imprimir" type="button" cor="ouro" disabled={!ficha} onClick={() => window.print()}><Impressora />Imprimir</Botao>
          <Botao type="button" cor="claro" onClick={() => aoFechar()}><I.Fechar className="h-4 w-4" />Fechar</Botao>
        </div>
      </div>
      {erro && <p role="alert" className="fi-erro">Não consegui abrir a ficha: {erro}</p>}
      {ficha && <Folha ficha={ficha} emitidaEm={emitidaEm} />}
    </div>,
    document.body,
  );
}
