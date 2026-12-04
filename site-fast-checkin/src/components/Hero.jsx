import { hero } from '../content.js';
import Reveal from './Reveal.jsx';

// Foto em tela cheia. A frase fica em preto, centralizada, sobre um quadro branco translúcido.
//
// AJUSTES RÁPIDOS (no <Reveal> abaixo):
//  - Mais ou menos transparente: troque o número de  bg-white/40  (0 = invisível, 100 = branco total).
//  - Descer o quadro: troque  top-0  por  top-[8vh]  (maior número = mais para baixo).
//  - Subir o quadro:  troque  top-0  por  -top-[8vh].
export default function Hero() {
  return (
    <section id="inicio" className="relative h-screen min-h-[620px] overflow-hidden">
      <img
        src={hero.imagem}
        alt={hero.alt}
        className="hero-zoom absolute inset-0 h-full w-full object-cover object-[30%_center]"
      />
      <div className="relative z-10 mx-auto flex h-full max-w-[1250px] items-center justify-center px-5">
        <Reveal
          tipo="cima"
          atraso={250}
          className="relative top-0 w-full max-w-[760px] rounded-lg bg-white/40 px-6 py-8 text-center shadow-lg ring-1 ring-white/50 backdrop-blur-[2px] md:px-10 md:py-10"
        >
          <h1 className="font-titulo text-3xl font-extrabold leading-tight text-black md:text-5xl">
            {hero.titulo}
          </h1>
        </Reveal>
      </div>
    </section>
  );
}
