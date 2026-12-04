import { sobre } from '../content.js';
import Reveal from './Reveal.jsx';

export default function Sobre() {
  return (
    <section id="sobre" className="overflow-hidden bg-fundo py-20 md:py-32">
      <div className="mx-auto grid max-w-[1250px] items-start gap-10 px-5 md:grid-cols-2 md:gap-9">
        <Reveal
          as="img"
          tipo="esquerda"
          src={sobre.imagem}
          alt={sobre.alt}
          className="aspect-[1.8] w-full object-cover"
          loading="lazy"
        />
        <div className="md:pr-10">
          <Reveal as="h2" tipo="direita" atraso={150} className="font-titulo text-[26px] font-bold leading-tight text-tinta">
            {sobre.titulo}
          </Reveal>
          <Reveal as="p" tipo="direita" atraso={300} className="mt-8 text-[18px] leading-[1.55] text-tinta md:mt-14 md:text-[19px]">
            {sobre.texto}
          </Reveal>
        </div>
      </div>
    </section>
  );
}
