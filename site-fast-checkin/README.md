# Site Fast Check-In

Home, planos e pagamento (simulado) do produto, em React + JavaScript + Tailwind CSS (Vite). Roda sozinho, sem a API.

## Rodar

```powershell
cd site-fast-checkin
npm.cmd install      # só na primeira vez (precisa de internet; as fontes ficam salvas no projeto)
npm.cmd run dev      # http://localhost:5175
```

`npm.cmd run build` gera a versão final em `dist/`. Em hospedagem estática, configure o servidor para devolver o `index.html` em `/planos` e `/pagamento` (as páginas trocam sem recarregar, sem biblioteca de rotas).

## Páginas

| Endereço | Arquivo |
|---|---|
| `/` (home) | `src/pages/Home.jsx` |
| `/planos` | `src/pages/Planos.jsx` |
| `/pagamento?plano=mensal\|semestral\|anual` | `src/pages/Pagamento.jsx` |

Ligações com a home: o menu (Início, Sobre nós, Serviços e planos, Contato) é o mesmo em todas as páginas, e o botão "Ver planos" da home e os links "Mais" dos serviços levam a `/planos`. Em `/planos` há um botão branco "Voltar à página inicial".

**Sou cliente:** o botão no canto do cabeçalho abre o painel da recepção/administração (`painel-fast-checkin`, por padrão em `http://localhost:5173`). Para outro endereço, crie um arquivo `.env` nesta pasta com `VITE_URL_PAINEL=https://seu-endereco` (ou troque o valor padrão em `src/content.js`, `cliente.href`). O painel tem o botão "Voltar ao site" no caminho de volta.

## Onde mexer

| O que | Onde |
|---|---|
| Textos, menu, contatos, **planos e valores** | `src/content.js` |
| Cores de cada plano ao passar o mouse | `src/content.js` (`cor.fundo` e `cor.botao` de cada plano) |
| Fotos | `src/assets/` (troque o arquivo mantendo o nome) |
| Cores e fontes do site (inclui `vinho`, `ouro` e `creme`, usadas no cabeçalho da página de planos) | `tailwind.config.js` |
| Rodapé vinho só na página de planos | `variante="tema"` em `src/pages/Planos.jsx`; as cores ficam em `src/components/Rodape.jsx` |
| Cabeçalho: barra que desliza entre as abas, cores de cada página | `src/components/Header.jsx` (`ESTILO`); qual cor cada página usa: `VARIANTES` em `src/App.jsx` |
| Quadro branco translúcido do início | `src/components/Hero.jsx` (há um comentário no topo com os ajustes) |
| Fundo da página de planos (foto nítida nas laterais, borrada atrás dos planos) | `src/assets/fundo-planos.jpg`; borrão (`blur-[6px]`) e véu branco (`bg-white/40`) em `src/pages/Planos.jsx`; largura da faixa borrada em `.mascara-centro` (`src/index.css`) |
| Animação de aparecer ao rolar | `src/components/Reveal.jsx` |
| Regras do cartão (número, validade, CVV) | `src/pagamento.js` |

## Pagamento: é uma simulação

- Os valores dos planos são **exemplos**. Troque em `src/content.js` (`planos.lista`); o valor por mês e a economia são calculados sozinhos.
- A tela de cartão valida número (algoritmo de Luhn), validade e CVV, mas **não cobra nada**: os dados ficam só na memória da página, não vão para a URL, o console, o armazenamento do navegador nem para servidor algum, e são apagados ao concluir. Só os 4 últimos dígitos aparecem na confirmação.
- A tela traz o aviso de demonstração e o botão "Usar cartão de teste" (número público de teste, não é um cartão real).
- Para cobrar de verdade, não use este formulário: use os campos hospedados de um gateway (Stripe, Mercado Pago, etc.), para que o número do cartão nunca passe pelo seu site nem pela sua API.

## Pendências conhecidas

- O texto da newsletter ainda é o texto de exemplo do modelo, e o formulário não envia o e-mail a lugar nenhum.
- Os botões "Mais" dos serviços ainda não levam a lugar nenhum.
