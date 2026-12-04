# Totem do hóspede · Fast Check-in (M18)

React + JavaScript + Tailwind CSS (Vite). É o autoatendimento do hóspede. Ele conversa com a API Java, e a API conversa com o painel da recepção.

## Fluxo
1. **Autorização:** o hóspede aceita o uso dos dados (obrigatório). Há um aceite **opcional** de biometria facial.
2. **Estadia:** escolhe quantas noites.
3. **Frente do documento:** a câmera abre como um **scanner** (veja abaixo).
4. **Verso do documento:** o mesmo scanner. Se o documento não tem verso, o hóspede toca em "Meu documento não tem verso".
5. **Rosto (só se aceitou a biometria):** selfie. A API compara com a foto da frente do documento (M17) e grava só o resultado. O hóspede não vê o resultado: a recepção vê a coluna **Rosto** no painel e confere pessoalmente quando preciso.
6. **Conferir:** os dados lidos aparecem em cartões grandes, com o documento fotografado ao lado (toque para ampliar). O hóspede corrige o que estiver errado.
7. **Pronto:** a tela fica **aguardando a confirmação da recepção**. Quando o recepcionista confirma a ficha no painel, o totem mostra "Check-in confirmado" e orienta a retirar a chave.

Se o hóspede **não aceita a biometria**, nenhuma foto do rosto é tirada e a recepção confere pessoalmente. Se o OCR não lê os 5 campos, a API não salva nada, e o totem oferece nova foto ou digitação dos dados.

## O scanner de documento
- **Moldura** do tamanho de um cartão (RG/CNH). A foto é **recortada na moldura**, então só o documento segue para a leitura.
- **Três indicadores ao vivo:** **Luz** (nem escuro nem estourado), **Foco** (nitidez) e **Firme** (sem tremer). Uma mensagem diz o que ajustar (inclusive "Pouca luz" quando a imagem está escura demais).
- **Captura automática:** com tudo certo por cerca de 1,5 s, o totem fotografa sozinho (a barra de progresso enche). O botão **Fotografar agora** sempre funciona.
- Depois da foto, o hóspede confirma se está legível ou tira outra.
- **Frente e verso viram uma imagem só** (frente em cima, verso embaixo) antes do envio, então a API e o OCR não mudaram. Nas 10 imagens fictícias do projeto, juntar um verso com texto não alterou nenhum campo lido. A comparação do rosto usa só a frente.
- Os limites de luz, foco e firmeza estão em `src/qualidade.js` e foram calibrados com documentos fictícios. Se a captura automática disparar cedo demais ou nunca disparar na câmera do totem, ajuste só os números de `LIMITES`. Teste com `npm run teste:qualidade`. Para os cálculos de data, CPF e imagem: `npm run teste:imagem`.

## Como o totem fala com o painel
Eles não se chamam direto: os dois usam a API. O totem cria a ficha (`POST /fnrh-registrations/from-document`) e, se houver aceite, registra o consentimento facial e chama `face-check`. O painel lista as fichas (atualiza a cada 10 s) e a recepção confirma (`POST /{id}/confirm`). O totem consulta a ficha a cada 5 s (`GET /fnrh-registrations/{id}`) e muda a tela quando o status vira `CONFIRMED`.

## Como rodar
Use o `iniciar-tudo.ps1` da raiz do projeto, ou manualmente:
1. API Java em `localhost:8080`, o serviço de OCR em `127.0.0.1:8001` e o serviço facial em `127.0.0.1:8002`, com as chaves iguais às da API.
2. No painel (perfil Administrador), crie em **Usuários** um usuário com o perfil **Totem**. Crie também um hotel.
3. Neste projeto: `copy .env.example .env` e preencha o usuário e a senha do totem. Não use o `admin` nem um Recepcionista.
4. `npm install` (baixa também as fontes locais) e `npm run dev` (no PowerShell, se o `npm` for bloqueado, use `npm.cmd`). Abra **http://localhost:5174** (a câmera só funciona em `localhost` ou HTTPS) e permita a câmera.

## Limites desta versão
- **Credenciais no navegador:** as variáveis `VITE_*` vão para o código que o navegador baixa. Por isso o usuário deve ter o perfil **Totem**, que na API só cria a estadia, o hóspede e a ficha, lê o hotel, registra o consentimento, compara o rosto e consulta a situação da ficha. Ele não lista, não apaga e não confirma nada. Mesmo assim, troque a senha do totem se ela vazar.
- **"Preciso de ajuda" não avisa a recepção:** só liga o atendimento assistido (o hóspede ainda lê e aceita a autorização). O aviso ao painel precisa de uma rota nova na API.
- **A estadia é criada pelo totem** (chegada hoje, pelo número de noites). Com a M20 (hotel simulado), ela virá da reserva.
- Se a leitura falhar e o hóspede desistir, a estadia criada fica sem ficha.
- Não testado com documentos e câmeras reais: os limites do scanner e a leitura de frente e verso foram validados só com imagens fictícias e câmera simulada. Faça um teste com a câmera do totem e ajuste os limites se precisar.
- **Duplicidade:** o mesmo hóspede lido duas vezes cria dois cadastros (limite da M15).
- A comparação facial ainda não tem prova de vida nem limites calibrados (M19).
- As fotos ficam só na memória do navegador e são liberadas ao enviar, ao terminar ou após 90 s sem toque (aviso aos 60 s).
- Use **só documentos fictícios** e fotos suas ou de quem autorizou nos testes.

## Qual câmera o totem abre (e o problema do DroidCam)

O navegador, sem instrução, abre a câmera **padrão** do Windows. Programas como **DroidCam, Iriun, OBS, Camo, ManyCam, EpocCam** instalam uma câmera virtual que costuma ficar em primeiro lugar, e o resultado era a tela preta com "Start DroidCam" no lugar da imagem. Agora (`src/camera.js` e `src/useCamera.js`):

- **O totem escolhe sozinho a câmera de verdade.** Câmeras virtuais ficam por último; para o documento ele prefere a traseira/externa e, para o rosto, a frontal.
- **Primeira visita:** o navegador só mostra os nomes das câmeras depois da permissão. Por isso o totem abre a padrão, lê os nomes e, se achar uma câmera real melhor (a padrão era virtual), troca na hora. Nas telas seguintes abre direto a certa.
- **Trocar câmera:** o botão aparece quando há mais de uma câmera. A lista marca as virtuais ("Câmera virtual (celular ou programa)") e tem **Escolher sozinho** para voltar ao automático. A escolha de **quem está no balcão** fica lembrada neste navegador, uma para o documento e outra para o rosto.
- **Quer usar o celular como câmera?** Abra o DroidCam Client, conecte e, no totem, toque em **Trocar câmera** e escolha o DroidCam. Ele será lembrado. Se a câmera virtual abrir mas não mandar imagem, o scanner avisa para abrir o programa do celular ou escolher outra.
- Se a câmera recusar a resolução pedida (comum em câmeras virtuais), o totem tenta pedidos mais simples. Uma câmera **escolhida** nunca é trocada pela padrão sem a pessoa pedir.
- Quando a câmera não abre, a tela diz o motivo e o que fazer: permissão negada, nenhuma câmera, câmera ocupada (Zoom, Teams, outra aba), endereço sem `localhost`/HTTPS. Sempre com **Tentar de novo**.
- Câmera ligada ou desligada com o totem aberto (ex.: o celular conectou no DroidCam) atualiza a lista sozinha.
- A versão gratuita do DroidCam limita a 640x480; para documentos, prefira HD (versão paga, Iriun, Camo ou iVCam).
- Testes: `npm run teste:camera`.

## Visual e navegação

- **Mesma marca do site de apresentação:** vinho, ouro e creme; títulos em Archivo, texto em Roboto, logo em Syne. As fontes vêm dos pacotes `@fontsource/*` (instalados com `npm install`), então funcionam **sem internet**.
- **Ícones em SVG** (`src/Icone.jsx`). Os PNGs antigos de `public/icons` tinham fundo preenchido e apareciam como quadrados sólidos; eles não são mais usados e podem ser apagados.
- **Layout de totem:** a tela ocupa exatamente a altura do monitor, o vídeo da câmera se ajusta ao espaço disponível e a **barra de botões fica sempre visível** embaixo (antes, em telas baixas, botões como "Preciso de ajuda" e "Fotografar agora" ficavam cortados). Funciona em monitor 16:9, totem em pé (1080x1920) e celular.
- **Voltar** em todas as telas do fluxo, até o início. Os passos do topo mostram onde o hóspede está.
- **Inatividade:** após 60 s sem toque aparece "Você ainda está aí?" com contagem de 30 s. Sem resposta, o totem volta ao início e apaga fotos e dados da memória. Não conta durante a leitura do documento nem na tela final (que tem tempo próprio).
- **Erros em português claro:** se a API estiver desligada ou lenta, o hóspede vê "Não consegui falar com o sistema do hotel. Procure a recepção." ou "O sistema demorou demais…", e não "Failed to fetch". Pedidos têm limite de tempo (20 s; 150 s para a leitura do documento) e a tela de leitura tem **Cancelar**. Se a sessão do totem vencer, ele entra de novo sozinho.
- **Data de nascimento** com máscara dd/mm/aaaa, e o CPF é conferido pelos dígitos verificadores (só marca "Confira"; não bloqueia o hóspede).

## Documento lido pela metade

Se o OCR não achar algum campo (por exemplo o CPF, que muitos RGs antigos não trazem), a API não grava nada incompleto e responde `DOCUMENTO_INCOMPLETO`, junto com os campos que **conseguiu ler** (`partial`). O totem abre a tela **Conferir** com esses campos já preenchidos (cada um com "Lido" e o botão Corrigir) e só o que faltou aberto para digitar, com as fotos ao lado e o aviso "Não conseguimos ler: CPF". O hóspede digita o que falta, a ficha é criada pelo caminho normal (`POST /guests` + `POST /fnrh-registrations`) e, se ele aceitou a biometria, a comparação do rosto também é feita. Os dados lidos ficam só na memória do totem e a resposta da API não vai para o cache. Se o OCR não leu nada, todos os campos começam em branco.

## Prova de vida simples (M19)

Quando o hóspede aceita a comparação do rosto, a etapa **Seu rosto** tem duas fotos: a primeira olhando para a câmera e a segunda **de lado** (contagem de 3 segundos, a foto sai sozinha). O totem envia as duas na comparação (`movementImage`) e a API confere se houve movimento. Se não for confirmado, a coluna **Rosto** do painel mostra "Revisar" e a recepção confere pessoalmente; **ninguém é aprovado nem barrado só por isso**. O botão **Não consigo virar o rosto** pula a segunda foto (por exemplo, para quem tem dificuldade de movimento): a comparação segue sem prova de vida.

Limites: dificulta mostrar uma única foto parada, mas não impede vídeo, máscara ou foto movida na frente da câmera.
