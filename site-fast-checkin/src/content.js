// Todos os textos da página ficam aqui, para trocar sem mexer nos componentes.
import imgHero from './assets/recepcao-totem.jpg';
import imgAcolhimento from './assets/recepcao-acolhimento.jpg';
import imgFundoPlanos from './assets/fundo-planos.jpg';

export const marca = 'Fast Check-In';

// Botão "Sou cliente": leva ao painel da recepção/administração (projeto painel-fast-checkin).
// Em outro endereço (hospedagem), defina VITE_URL_PAINEL num arquivo .env ou troque o valor padrão abaixo.
export const cliente = {
  rotulo: 'Sou cliente',
  href: import.meta.env?.VITE_URL_PAINEL || 'http://localhost:5173',
};

// Botão "Criar conta": começa o cadastro (conta, plano, pagamento) e dá acesso ao painel.
export const conta = { rotulo: 'Criar conta', href: '/cadastro' };

export const menu = [
  { rotulo: 'Início', href: '/', rotas: ['/'] },
  { rotulo: 'Sobre nós', href: '/#sobre' },
  { rotulo: 'Serviços e planos', href: '/planos', rotas: ['/planos', '/pagamento', '/cadastro'] },
  { rotulo: 'Contato', href: '#contato' },
];

export const hero = {
  imagem: imgHero,
  alt: 'Saguão de hotel com um totem de autoatendimento e a recepção ao fundo',
  titulo: 'Check-in rápido, seguro e sem filas.',
};

export const sobre = {
  imagem: imgAcolhimento,
  alt: 'Recepcionista conversando com um hóspede no balcão do hotel',
  titulo: 'Menos digitação, mais acolhimento',
  texto:
    'Chega de filas nos horários de pico e erros de digitação na FNRH que geram retrabalho no faturamento. Com o Fast Check-in, o documento do hóspede é lido automaticamente e os dados seguem direto para conferência rápida do recepcionista — devolvendo à sua equipe tempo para focar na experiência da estadia.',
};

export const servicos = [
  {
    icone: 'predio',
    titulo: 'Autoatendimento & Painel',
    texto:
      'Interface simples no totem ou tablet para o hóspede e painel web para o recepcionista auditar pendências, revisar campos e confirmar o check-in com controle total.',
    href: '/planos',
  },
  {
    icone: 'cadeado',
    titulo: 'Biometria & Privacidade LGPD',
    texto:
      'Comparação facial assistida sem salvar fotos em disco, consentimento registrado por finalidade, trilha completa de auditoria e anonimização automática de dados.',
    href: '/planos',
  },
  {
    icone: 'ficha',
    titulo: 'FNRH Automática via OCR',
    texto:
      'Leitura inteligente de RG e CNH diretamente em memória, com correção de inclinação e preenchimento automático da Ficha Nacional de Registro de Hóspedes.',
    href: '/planos',
  },
];

export const visao = {
  titulo: 'Nossa visão',
  texto:
    'Modernizar a hospitalidade brasileira com automação modular, unindo inteligência artificial, total respeito à LGPD e controle humano em cada decisão — transformando a chegada do hóspede no melhor momento da estadia.',
};

export const chamada = {
  titulo: 'Leve a recepção do seu hotel a um novo nível',
  texto: 'Hardware acessível, integração via API REST e retorno imediato sobre o investimento.',
  botao: 'Ver planos',
  href: '/planos',
};

export const rodape = {
  contatoTitulo: 'Entre em contato',
  contatos: [
    { rotulo: 'Visite-nos', valor: 'Surubim' },
    { rotulo: 'Entre em contato conosco', valor: '81 99963-2775', href: 'tel:+5581999632775' },
    { rotulo: 'E-mail', valor: 'eduardobatis52@gmail.com', href: 'mailto:eduardobatis52@gmail.com' },
  ],
  newsletterTitulo: 'Assina a nossa newsletter',
  newsletterTexto: 'Aqui é onde o seu texto começa. Basta clicar e começar a escrever.',
  copyright: '© 2026 Fast Check-In',
};

// ---- Planos e pagamento ----
// ATENÇÃO: os valores abaixo são EXEMPLOS para o protótipo. Troque pelos valores reais.
export const planos = {
  fundo: imgFundoPlanos,
  eyebrow: 'Nossos serviços e planos',
  titulo: 'Escolha o plano ideal para o seu hotel',
  subtitulo: 'Todos os planos incluem os mesmos recursos. Quanto maior o período, menor o valor por mês.',
  recursos: [
    'Totem ou tablet de autoatendimento para o hóspede',
    'Leitura de RG e CNH por OCR',
    'Comparação facial assistida',
    'Painel web para o recepcionista',
    'Integração com o sistema do hotel via API REST',
    'Consentimento e trilha de auditoria (LGPD)',
  ],
  // cor.fundo: cor que "enche" o cartão quando o mouse passa; cor.botao: cor do texto do botão nesse momento.
  lista: [
    {
      id: 'mensal', nome: 'Mensal', meses: 1, valor: 299, cobranca: 'Cobrança mensal',
      cor: { fundo: 'bg-[#3e4c62]', botao: 'group-hover:text-[#3e4c62] group-focus-within:text-[#3e4c62]' },
    },
    {
      id: 'semestral', nome: 'Semestral', meses: 6, valor: 1615, cobranca: 'a cada 6 meses',
      cor: { fundo: 'bg-[#0f766e]', botao: 'group-hover:text-[#0f766e] group-focus-within:text-[#0f766e]' },
    },
    {
      id: 'anual', nome: 'Anual', meses: 12, valor: 2870, cobranca: 'a cada 12 meses',
      cor: { fundo: 'bg-[#b45309]', botao: 'group-hover:text-[#b45309] group-focus-within:text-[#b45309]' },
    },
  ],
};

export const cadastro = {
  titulo: 'Crie a sua conta',
  subtitulo: 'Cadastre-se para acessar o painel da recepção do seu hotel. Depois você escolhe o plano e faz o pagamento.',
  aceite: 'Concordo que o Fast Check-In use estes dados para criar e gerenciar a minha conta (LGPD).',
  botao: 'Continuar para os planos',
  botaoPagamento: 'Continuar para o pagamento',
  jaTenho: 'Já tem uma conta',
};

export const pagamento = {
  titulo: 'Pagamento com cartão',
  aviso:
    'Ambiente de demonstração: nenhuma cobrança é feita e os dados do cartão não saem do seu navegador. Não digite um cartão real; use o cartão de teste.',
  botaoTeste: 'Usar cartão de teste',
  botaoPagar: 'Simular pagamento',
  semPlano: 'Escolha um plano para continuar.',
  semConta: 'Antes de pagar, crie a sua conta: é com ela que você vai entrar no painel.',
  criarConta: 'Criar conta',
  criandoConta: 'Criando a sua conta…',
  concluidoTitulo: 'Conta criada!',
  concluidoTexto: 'Nenhuma cobrança foi feita e nenhum dado do cartão foi enviado ou guardado.',
  concluidoPainel: 'Agora é só entrar no painel com o usuário e a senha que você cadastrou.',
  entrarPainel: 'Entrar no painel',
  corrigirCadastro: 'Corrigir o cadastro',
};
