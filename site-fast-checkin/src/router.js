// Roteador mínimo (sem biblioteca): endereços /, /planos e /pagamento, e rolagem até seções (#sobre, #contato...).
import { createElement, useEffect, useState } from 'react';

const EVENTO = 'fci:navegar';

function atual() {
  const { pathname, search, hash } = window.location;
  return { caminho: pathname.replace(/\/+$/, '') || '/', busca: search, hash };
}

export function rolarPara(hash) {
  const id = decodeURIComponent((hash || '').replace(/^#/, ''));
  const el = id ? document.getElementById(id) : null;
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  else window.scrollTo({ top: 0, behavior: 'instant' });
}

export function navegar(destino) {
  if (destino.startsWith('#')) {
    rolarPara(destino);
    return;
  }
  const url = new URL(destino, window.location.origin);
  if (url.origin !== window.location.origin) {
    window.location.href = destino;
    return;
  }
  window.history.pushState({}, '', url.pathname + url.search + url.hash);
  window.dispatchEvent(new Event(EVENTO));
  // espera a nova página aparecer para então rolar
  window.setTimeout(() => rolarPara(url.hash), 60);
}

export function useRota() {
  const [rota, setRota] = useState(atual);
  useEffect(() => {
    const atualizar = () => setRota(atual());
    window.addEventListener('popstate', atualizar);
    window.addEventListener(EVENTO, atualizar);
    return () => {
      window.removeEventListener('popstate', atualizar);
      window.removeEventListener(EVENTO, atualizar);
    };
  }, []);
  return rota;
}

// Link interno: troca de página sem recarregar. Ctrl/Cmd+clique continua abrindo em outra aba.
export function Link({ href, onClick, children, ...resto }) {
  function clicar(e) {
    if (onClick) onClick(e);
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (!href.startsWith('/') && !href.startsWith('#')) return;
    e.preventDefault();
    navegar(href);
  }
  return createElement('a', { href, onClick: clicar, ...resto }, children);
}
