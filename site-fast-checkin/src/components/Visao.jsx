import { visao } from '../content.js';
import Reveal from './Reveal.jsx';

export default function Visao() {
  return (
    <section className="padrao-topo overflow-hidden bg-ardosia py-20 md:py-28">
      <div className="mx-auto max-w-[900px] px-5">
        <Reveal as="h2" tipo="cima" className="text-center font-titulo text-4xl font-extrabold text-white md:text-5xl">
          {visao.titulo}
        </Reveal>
        <Reveal as="blockquote" tipo="cima" atraso={200} className="mx-auto mt-14 flex max-w-[780px] gap-5 md:mt-20 md:gap-8">
          <span aria-hidden="true" className="select-none font-titulo text-[96px] font-extrabold leading-[0.8] text-white/35 md:text-[120px]">
            “
          </span>
          <p className="pt-2 text-center text-xl leading-[1.5] text-slate-200 md:text-[26px]">{visao.texto}</p>
        </Reveal>
      </div>
    </section>
  );
}
