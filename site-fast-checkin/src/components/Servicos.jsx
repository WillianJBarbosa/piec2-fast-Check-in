import { servicos } from '../content.js';
import { iconesServico, Seta } from './Icons.jsx';
import Reveal from './Reveal.jsx';

export default function Servicos() {
  return (
    <section id="servicos" className="overflow-hidden bg-fundo pb-20 md:pb-28">
      <div className="mx-auto grid max-w-[1250px] gap-14 px-5 md:grid-cols-3 md:gap-12">
        {servicos.map((s, i) => {
          const Icone = iconesServico[s.icone];
          return (
            <Reveal as="article" key={s.titulo} tipo="cima" atraso={i * 180}>
              <Icone />
              <h3 className="mt-14 text-[22px] font-normal leading-tight text-tinta">{s.titulo}</h3>
              <p className="mt-4 text-sm leading-[1.6] text-neutral-800">{s.texto}</p>
              <a href={s.href} className="mt-8 inline-flex items-center gap-2 text-sm text-tinta">
                <span className="underline underline-offset-2">Mais</span>
                <Seta className="h-3.5 w-3.5" />
              </a>
            </Reveal>
          );
        })}
      </div>
    </section>
  );
}
