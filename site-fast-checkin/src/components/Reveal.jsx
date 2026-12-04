import { useEffect, useRef, useState } from 'react';

// Faz o elemento "aparecer" (esmaecendo e deslizando um pouco) quando entra na tela ao rolar a página.
// tipo: 'cima' | 'esquerda' | 'direita' | 'zoom'   atraso: milissegundos (para aparecer em sequência)
// Quem pede "reduzir movimento" no sistema vê tudo já no lugar, sem animação.
const escondido = {
  cima: 'translate-y-10',
  esquerda: '-translate-x-12',
  direita: 'translate-x-12',
  zoom: 'scale-95',
};

export default function Reveal({ as: Tag = 'div', tipo = 'cima', atraso = 0, className = '', children, ...resto }) {
  const ref = useRef(null);
  const [visivel, setVisivel] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    if (typeof IntersectionObserver === 'undefined') {
      setVisivel(true);
      return undefined;
    }
    const obs = new IntersectionObserver(
      ([entrada]) => {
        if (entrada.isIntersecting) {
          setVisivel(true);
          obs.disconnect();
        }
      },
      { threshold: 0.1 },
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  const estado = visivel
    ? 'opacity-100 translate-x-0 translate-y-0 scale-100'
    : `opacity-0 ${escondido[tipo] ?? escondido.cima}`;

  return (
    <Tag
      ref={ref}
      style={{ transitionDelay: visivel ? `${atraso}ms` : '0ms' }}
      className={`transition duration-700 ease-out will-change-transform motion-reduce:translate-x-0 motion-reduce:translate-y-0 motion-reduce:scale-100 motion-reduce:opacity-100 motion-reduce:transition-none ${estado} ${className}`}
      {...resto}
    >
      {children}
    </Tag>
  );
}
