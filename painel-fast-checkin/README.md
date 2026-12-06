# Painel da recepção · Fast Check-in

React + JavaScript + Tailwind CSS (Vite). Conversa com a API Java pela rota `/api`, usando um proxy do Vite.

O visual foi refeito para combinar com o site de apresentação (`site-fast-checkin`): mesmas fontes, azul acinzentado e dourado. **A lógica e as chamadas à API não mudaram**; só o visual.

## Usar de verdade (dados reais, sem demonstração)

O painel só usa dados reais quando você o abre com `npm.cmd run dev` (ou pelo `iniciar.bat`), com a API Java e o PostgreSQL no ar: nesse modo não existe a faixa amarela de demonstração e o login confere o usuário no banco. Se a API estiver desligada, a tela de entrada avisa em vez de dar erro solto.

**Primeiro acesso, senha esquecida ou banco sem usuários:** o administrador inicial só é criado quando a tabela de usuários está vazia (a API usa `ADMIN_USERNAME` e `ADMIN_PASSWORD`). Para criar ou redefinir um usuário direto no banco, use o `scripts\criar-usuario.bat` (fica na pasta `scripts`, ao lado dos outros atalhos): ele pergunta usuário, perfil e senha. Quem já entra como administrador cria os outros usuários pela tela **Usuários** do painel. Quem ainda não tem conta usa o link **Criar conta** da tela de entrada, que leva ao cadastro do site (conta, plano e pagamento simulado); a conta criada assim entra com o perfil de recepção (veja `SIGNUP_ROLE` no README da raiz).

## Ver o painel sem a API (modo demonstração)

Só para mostrar as telas num computador sem a API. Não use na apresentação com dados reais.

```powershell
npm install
npm run demo
```
Abra http://localhost:5173 e entre com **qualquer usuário e senha** (use `admin` para ver também Usuários e Auditoria). Os dados são fictícios e ficam só na memória da página (somem ao recarregar). Uns 20 segundos depois do login "chega" um check-in do totem, para mostrar a atualização automática. Nada disso roda no `npm run dev` normal.

## Ligação com o site
- No site, o botão **Sou cliente** abre este painel (`http://localhost:5173`; em outro endereço, defina `VITE_URL_PAINEL` no `.env` do site).
- Aqui, **Voltar ao site** leva ao site (`http://localhost:5175`; em outro endereço, defina `VITE_URL_SITE` num arquivo `.env` desta pasta).

## Como rodar

1. Suba a API Java com as variáveis de login definidas (além das de banco e criptografia):
   ```powershell
   $env:ADMIN_USERNAME = "admin"
   $env:ADMIN_PASSWORD = "uma-senha-forte"
   # JWT_SECRET precisa ser uma chave em Base64 com pelo menos 32 bytes. Gere uma:
   $b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
   $env:JWT_SECRET = [Convert]::ToBase64String($b)
   mvn spring-boot:run
   ```
2. Neste projeto (Node 18 ou superior):
   ```powershell
   npm install
   npm run dev
   ```
3. Abra http://localhost:5173 e entre com o usuário e a senha acima.

Quer só ver as telas, sem API nem banco? Use `npm run demo` (veja acima).

Se a API estiver em outra porta, mude o destino do proxy em `vite.config.js`.

## O que o painel faz
- Login com token (perfis Administrador e Recepcionista).
- Hóspedes: listar, buscar, cadastrar (com consentimento obrigatório) e excluir.
- Estadias: criar e excluir.
- Fichas FNRH: fila **Para revisar** (marcadas pela leitura do documento), confirmar pelo endpoint `/confirm`, criar e excluir.
- **Ficha FNRH completa (M22):** o botão **Nova ficha completa (FNRH)** abre o formulário com os dados da ficha (sexo, com a opção **Outro**; nacionalidade; contato; **CEP** da residência; procedência; destino; e o **apartamento**) e cadastra estadia, hóspede (com consentimento) e ficha de uma vez. O botão **Preencher com dados fictícios** monta uma ficha inventada para demonstrar (CPF gerado só para teste, e-mail `@example.com`). Nas fichas que já existem, **Completar dados** (ou **Ver dados**, quando a ficha já foi ao PMS) abre o mesmo formulário; a coluna **Dados FNRH** diz "Completa" ou "Faltam N", e a aba **Dados incompletos** filtra as que faltam. Só aviso: nada é bloqueado. A lista se atualiza a cada 10 s (pausa com a aba escondida), então os check-ins do totem aparecem sozinhos, cada um já com a ficha salva.
- **Imprimir ficha:** cada linha de Fichas FNRH (e o aviso depois de criar ou completar uma ficha) tem o botão **Imprimir ficha**, que abre uma folha **A4** com os dados da ficha, linhas em branco para o que falta, local e data e as assinaturas do hóspede e da recepção. **Imprimir** abre a impressão do navegador (impressora ou **Salvar como PDF**) e só a folha sai; **Esc** ou **Fechar** volta ao painel. A folha traz CPF e documento completos, e cada abertura fica na auditoria.
- **Resultado do rosto (M17):** a tabela de fichas tem a coluna **Rosto** (Compatível, Revisar ou Diferente). Numa ficha **pendente** sem resultado aparece "Sem comparação: conferir pessoalmente" (o hóspede não aceitou a biometria, ou o serviço facial não conseguiu comparar a tempo, como quando estava ocupado ou desligado: a recepção confere o rosto no balcão). Numa ficha já confirmada sem resultado, "Não verificado". Em Revisar ou Diferente, o recepcionista confere o hóspede pessoalmente e usa **Confirmar rosto**. Confirmar a ficha avisa quando o rosto ainda não foi conferido. O painel não captura nem envia fotos: o documento e a selfie são do totem, e a API guarda só o resultado.
- Administrador: tela **Usuários** (crie um usuário com o perfil **Totem** para o autoatendimento) e tela **Auditoria** (quem leu ou alterou dados pessoais, e rodar a retenção).
- Hotéis: listar; administradores adicionam e excluem.

Documentos fictícios apenas. Não use dados reais nos testes.

## Onde mexer no visual

| O que | Onde |
|---|---|
| Cores (`ardosia`, `ouro`, `papel`) e fontes | `tailwind.config.js` |
| Botões, selos de situação, tabelas, formulários | `src/ui.jsx` |
| Menu lateral, resumo no topo, "Voltar ao site" | `src/App.jsx` |
| Tela de entrada | `src/Login.jsx` |
| Telas (Início, Hóspedes, Estadias, Fichas, Hotéis, Usuários, Auditoria) | `src/views.jsx` |
| Formulário da ficha FNRH completa | `src/FichaCompleta.jsx` |
| Folha da ficha para imprimir (A4) e seu estilo | `src/FichaImpressao.jsx`, `src/ficha-impressao.css` |
| Regras, montagem da folha e gerador de dados fictícios da ficha completa | `src/fnrh.js` |
| Ícones | `src/icons.jsx` |
| API falsa do modo demonstração | `src/demo.js` |

## Teste da ficha completa

```powershell
npm test
```
Roda o `teste-ficha.mjs` (só Node, sem navegador, API nem banco): confere o gerador de dados fictícios (CPF válido, maior de idade, CEP, dentro das regras da API), as conferências do formulário, a montagem da folha de impressão (campo vazio vira linha em branco), a API falsa do modo demonstração (ficha sem máscara, CEP e sexo "Outro" validados) e se a lista de sexos bate com o enum `Sex` da API Java.

Para ver a folha, rode `npm run demo`, entre, abra **Fichas FNRH** e use **Imprimir ficha**.

## Limites
- O resultado do rosto só aparece depois que o totem (ou outro cliente) chamar a comparação facial da API. A comparação precisa do `facial-servico` rodando.
- O token de login fica na sessão do navegador (`sessionStorage`) e some ao fechar a aba.
- A lista de hóspedes mostra CPF e documento mascarados; e-mail e telefone também saem mascarados nas listas (o perfil completo só é carregado ao abrir **Completar dados**).
- A ficha completa não cobre estrangeiros nem menores, a residência é só o CEP, e país, estado e cidade de procedência e destino são texto livre (sem código IBGE). A folha impressa vem do navegador (sem PDF no servidor) e não é a FNRH oficial. Veja as limitações na seção **Ficha FNRH completa (M22)** do README da raiz.
