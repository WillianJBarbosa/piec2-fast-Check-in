import { chamada } from '../content.js';
import Reveal from './Reveal.jsx';
import { Link } from '../router.js';

export default function Chamada() {
  return (
    <section className="overflow-hidden bg-fundo py-24 md:py-32">
      <div className="mx-auto max-w-[860px] px-5 text-center">
        <Reveal as="h2" tipo="cima" className="font-titulo text-4xl font-extrabold leading-tight text-tinta md:text-5xl">
          {chamada.titulo}
        </Reveal>
        <Reveal as="p" tipo="cima" atraso={150} className="mt-6 text-sm text-neutral-800">
          {chamada.texto}
        </Reveal>
        <Reveal tipo="zoom" atraso={300}>
          <Link
            href={chamada.href}
            className="mt-10 inline-block rounded bg-neutral-600 px-12 py-3.5 text-[15px] text-white shadow-lg transition hover:bg-neutral-700"
          >
            {chamada.botao}
          </Link>
        </Reveal>
      </div>
    </section>
  );
}
