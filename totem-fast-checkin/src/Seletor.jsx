import { useState } from 'react';
import { ehVirtual, nomeAmigavel } from './camera';
import { Botao, Janela } from './ui';
import { Icone, Svg } from './Icone';

/*
 * "Trocar câmera": mostra todas as câmeras pelo nome (as virtuais, como DroidCam, vêm marcadas) para a pessoa escolher.
 * A escolha fica lembrada neste navegador. "Escolher sozinho" volta ao automático (que deixa as virtuais por último).
 * `cam` é o que o useCamera devolve.
 */
export function TrocarCamera({ cam, aberto: abertoFora, aoMudar }) {
  // Com `aberto` e `aoMudar` a tela de câmera sabe quando a janela está aberta (e pausa a foto automática).
  const [dentro, setDentro] = useState(false);
  const aberto = abertoFora ?? dentro;
  const setAberto = aoMudar ?? setDentro;
  if (!cam.podeTrocar) return null;
  const fechar = () => setAberto(false);
  return (
    <>
      <Botao cor="claro" onClick={() => setAberto(true)}><Svg nome="trocar" className="h-8 w-8" />Trocar câmera</Botao>
      {aberto && (
        <Janela rotulo="Escolher a câmera" aoFechar={fechar}>
          <div className="flex flex-col gap-4 rounded-3xl bg-papel p-6 shadow-cartao">
            <h2 className="flex items-center gap-3 font-titulo text-3xl font-extrabold text-vinho-escuro"><Icone nome="camera" className="h-9 w-9" />Qual câmera usar?</h2>
            <ul className="flex flex-col gap-3">
              {cam.cameras.map((c, i) => {
                const atual = c.deviceId === cam.atualId;
                const virtual = ehVirtual(c.label);
                return (
                  <li key={c.deviceId || i}>
                    <button type="button" aria-pressed={atual} onClick={() => { cam.escolher(c.deviceId); fechar(); }}
                      className={`flex w-full items-center gap-4 rounded-2xl border-4 bg-white p-4 text-left active:bg-vinho/10 ${atual ? 'border-vinho' : 'border-vinho/15'}`}>
                      <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full ${atual ? 'bg-vinho text-creme' : 'bg-vinho/10 text-vinho'}`}>{atual ? <Svg nome="check" className="h-6 w-6" /> : <Icone nome="camera" className="h-6 w-6" />}</span>
                      <span className="min-w-0 flex-1">
                        <span className="block break-words font-titulo text-2xl font-extrabold text-tinta">{nomeAmigavel(c.label) === 'Câmera sem nome' ? `Câmera ${i + 1}` : nomeAmigavel(c.label)}</span>
                        {virtual && <span className="mt-1 flex items-center gap-2 text-lg font-medium text-tinta/70"><Svg nome="virtual" className="h-5 w-5" />Câmera virtual (celular ou programa). Só funciona com o programa aberto e conectado.</span>}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
            <div className="flex flex-wrap justify-end gap-3">
              {cam.escolha && <Botao cor="claro" onClick={() => { cam.automatica(); fechar(); }}>Escolher sozinho</Botao>}
              <Botao onClick={fechar}>Fechar</Botao>
            </div>
          </div>
        </Janela>
      )}
    </>
  );
}

/* Tela quando a câmera não abre: diz o que houve e o que fazer, com "Tentar de novo" e a troca de câmera. */
export function ErroCamera({ cam, aoVoltar }) {
  const e = cam.erro;
  return (
    <div role="alert" className="flex w-full max-w-2xl flex-col items-center gap-5 rounded-3xl bg-white p-8 text-center shadow-cartao">
      <Svg nome="alerta" className="h-20 w-20 text-amber-600" />
      <h2 className="font-titulo text-4xl font-extrabold text-vinho-escuro">{e.titulo}</h2>
      <p className="text-2xl leading-snug">{e.texto}</p>
      <div className="flex flex-wrap justify-center gap-3">
        <Botao onClick={cam.tentarDeNovo}><Svg nome="refazer" className="h-8 w-8" />Tentar de novo</Botao>
        <TrocarCamera cam={cam} />
        {aoVoltar && <Botao cor="claro" onClick={aoVoltar}>Voltar</Botao>}
      </div>
    </div>
  );
}
