import { useEffect } from 'react';
import { Link, rolarPara, useRota } from './router.js';
import Home from './pages/Home.jsx';
import Planos from './pages/Planos.jsx';
import Pagamento from './pages/Pagamento.jsx';
import Cadastro from './pages/Cadastro.jsx';
import Header from './components/Header.jsx';
import Rodape from './components/Rodape.jsx';

// Cor do cabeçalho em cada página (as demais usam o fundo branco).
const VARIANTES = { '/': 'foto', '/planos': 'tema' };

const TITULOS = { '/': 'Fast Check-In', '/planos': 'Serviços e planos · Fast Check-In', '/pagamento': 'Pagamento · Fast Check-In', '/cadastro': 'Criar conta · Fast Check-In' };

function NaoEncontrada() {
  return (
    <>
      <main className="bg-fundo px-5 py-28 text-center">
        <h1 className="font-titulo text-4xl font-extrabold text-tinta">Página não encontrada</h1>
        <Link href="/" className="mt-8 inline-block rounded bg-ardosia px-8 py-3 text-white">Voltar à página inicial</Link>
      </main>
      <Rodape />
    </>
  );
}

export default function App() {
  const rota = useRota();

  useEffect(() => {
    document.title = TITULOS[rota.caminho] ?? 'Fast Check-In';
  }, [rota.caminho]);

  // abriu a página já com #sobre, #contato etc.: rola até a seção
  useEffect(() => {
    if (window.location.hash) window.setTimeout(() => rolarPara(window.location.hash), 150);
  }, []);

  let pagina;
  if (rota.caminho === '/') pagina = <Home />;
  else if (rota.caminho === '/planos') pagina = <Planos />;
  else if (rota.caminho === '/pagamento') pagina = <Pagamento />;
  else if (rota.caminho === '/cadastro') pagina = <Cadastro />;
  else pagina = <NaoEncontrada />;

  // O cabeçalho é um só e não é recriado ao trocar de página: assim a barra das abas desliza de uma aba para outra.
  return (
    <div className="relative">
      <Header variante={VARIANTES[rota.caminho] ?? 'solido'} />
      <div key={rota.caminho} className="pagina-entra">
        {pagina}
      </div>
    </div>
  );
}
