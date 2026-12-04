import { useState } from 'react';
import { rodape } from '../content.js';
import Reveal from './Reveal.jsx';

// variante 'tema' (só na página de planos): vinho com linha dourada em cima, igual ao cabeçalho dessa página.
export default function Rodape({ variante = 'padrao' }) {
  const [email, setEmail] = useState('');
  const [enviado, setEnviado] = useState(false);

  // Demonstração: o e-mail não vai para nenhum servidor (ainda não existe esse serviço).
  function enviar(e) {
    e.preventDefault();
    setEnviado(true);
    setEmail('');
  }

  return (
    <footer
      id="contato"
      className={`padrao-topo overflow-hidden text-white ${
        variante === 'tema' ? 'border-t-[3px] border-ouro bg-vinho' : 'bg-ardosia'
      }`}
    >
      <div className="mx-auto max-w-[1250px] px-5 pb-6 pt-16 md:pt-20">
        <div className="grid gap-14 md:grid-cols-2 md:gap-16">
          <Reveal tipo="cima">
            <h2 className="font-titulo text-[24px] font-bold">{rodape.contatoTitulo}</h2>
            <dl className="mt-5 space-y-4 text-sm leading-relaxed">
              {rodape.contatos.map((c) => (
                <div key={c.rotulo}>
                  <dt className="font-bold">{c.rotulo}</dt>
                  <dd className="text-slate-100">
                    {c.href ? <a href={c.href} className="underline underline-offset-2">{c.valor}</a> : c.valor}
                  </dd>
                </div>
              ))}
            </dl>
          </Reveal>

          <Reveal tipo="cima" atraso={200}>
            <h2 className="font-titulo text-[24px] font-bold">{rodape.newsletterTitulo}</h2>
            <p className="mt-5 text-sm text-slate-100">{rodape.newsletterTexto}</p>
            <form onSubmit={enviar} className="mt-8">
              <label htmlFor="email-newsletter" className="block text-sm text-slate-100">
                E-mail <span aria-hidden="true">*</span>
              </label>
              <input
                id="email-newsletter"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full border-0 border-b border-white/70 bg-transparent py-2 text-white outline-none focus:border-white"
              />
              <button type="submit" className="mt-6 rounded-sm bg-white px-4 py-3 text-sm text-black hover:bg-slate-100">
                Enviar
              </button>
              {enviado && (
                <p role="status" className="mt-3 text-sm text-slate-100">
                  Obrigado! (demonstração: o e-mail não foi enviado a nenhum servidor)
                </p>
              )}
            </form>
          </Reveal>
        </div>

        <Reveal tipo="cima" atraso={350} className="mt-14 border-t border-white/30 pt-5 text-center text-xs text-slate-100">
          {rodape.copyright} <span aria-hidden="true">•</span>{' '}
          <a href="#" className="underline underline-offset-2">Cookies</a>
        </Reveal>
      </div>
    </footer>
  );
}
