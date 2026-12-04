import Hero from '../components/Hero.jsx';
import Sobre from '../components/Sobre.jsx';
import Servicos from '../components/Servicos.jsx';
import Visao from '../components/Visao.jsx';
import Chamada from '../components/Chamada.jsx';
import Rodape from '../components/Rodape.jsx';

export default function Home() {
  return (
    <>
      <Hero />
      <main>
        <Sobre />
        <Servicos />
        <Visao />
        <Chamada />
      </main>
      <Rodape />
    </>
  );
}
