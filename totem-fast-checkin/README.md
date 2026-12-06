# Totem do hóspede · Fast Check-in (M18)

React + JavaScript + Tailwind CSS (Vite). É o autoatendimento do hóspede. Ele conversa com a API Java, e a API conversa com o painel da recepção.

## Fluxo
1. **Autorização:** o hóspede aceita o uso dos dados (obrigatório). Há um aceite **opcional** de biometria facial.
2. **Estadia:** escolhe quantas noites.
3. **Frente do documento:** a câmera abre como um **scanner** (veja abaixo).
4. **Verso do documento:** o mesmo scanner. Se o documento não tem verso, o hóspede toca em "Meu documento não tem verso".
5. **Rosto (só se aceitou a biometria):** selfie e uma foto de lado. A **leitura do documento começa logo depois da foto do verso** e roda enquanto o hóspede tira as fotos do rosto; quando elas acabam, o resultado já costuma estar pronto (a leitura é a parte mais demorada do check-in). Se o hóspede refizer o verso, a leitura é refeita; se desistir nessa etapa, a ficha pendente já existe e a recepção a vê como "Sem comparação". Para ler só depois de todas as fotos, defina `VITE_LEITURA_ANTECIPADA=0` no `.env` do totem. Depois do envio, a API compara a selfie com a foto da frente do documento (M17) e grava só o resultado. O hóspede não vê o resultado: a recepção vê a coluna **Rosto** no painel e confere pessoalmente quando preciso.
6. **Conferir:** os dados lidos aparecem em cartões grandes, com o documento fotografado ao lado (toque para ampliar). O hóspede corrige o que estiver errado. Se a leitura saiu errada demais, o botão **Ler o documento de novo** (com confirmação) descarta o que foi lido e volta às fotos, sem repetir o aceite nem as noites. A ficha pendente da primeira leitura continua na API (o totem não tem permissão de apagar), como quando o totem volta ao início sem concluir; a recepção confirma só a ficha certa.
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
Eles não se chamam direto: os dois usam a API. O totem cria a ficha (`POST /fnrh-registrations/from-document`) e, se houver aceite, registra o consentimento facial e chama `face-check` (em segundo plano, com nova tentativa se o serviço estiver ocupado). O painel lista as fichas (atualiza a cada 10 s) e a recepção confirma (`POST /{id}/confirm`). O totem consulta a ficha a cada 5 s (`GET /fnrh-registrations/{id}`) e muda a tela quando o status vira `CONFIRMED`.

## Como rodar
Use o `iniciar.bat` da raiz do projeto (ele chama o `scripts\iniciar-tudo.ps1`), ou manualmente:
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
- **Tablet ou celular como totem:** o navegador só libera a câmera em `localhost` ou HTTPS, e o tablet acessa pelo IP do computador, então use **`iniciar-tablet.bat`** (em vez de `iniciar.bat`; se o sistema já estava rodando, dê dois cliques em `parar.bat` antes). Ele sobe o totem em HTTPS com certificado próprio (instala o plugin `@vitejs/plugin-basic-ssl` na hora, precisa de internet no computador) e mostra no fim o endereço `https://IP-DO-COMPUTADOR:5174`. No tablet (na mesma rede Wi-Fi do computador): abra o endereço, toque em **Avançado** e **Continuar** no aviso de certificado (é normal) e permita a câmera. O totem já escolhe sozinho a câmera **traseira para o documento** e a **frontal para o rosto**. Se não abrir: o Windows pode ter perguntado sobre o Firewall do Node.js (permita em redes **Privadas**), a rede do Wi-Fi pode estar como "Pública" no Windows, ou o Wi-Fi pode isolar os aparelhos (rede de visitantes, de faculdade); nesse caso use o roteador do celular. Em Android com Chrome também dá para continuar em HTTP: abra `chrome://flags/#unsafely-treat-insecure-origin-as-secure`, escreva `http://IP-DO-COMPUTADOR:5174`, ative e reinicie o Chrome.
- Se a câmera recusar a resolução pedida (comum em câmeras virtuais), o totem tenta pedidos mais simples. Uma câmera **escolhida** nunca é trocada pela padrão sem a pessoa pedir.
- Quando a câmera não abre, a tela diz o motivo e o que fazer: permissão negada, nenhuma câmera, câmera ocupada (Zoom, Teams, outra aba), endereço sem `localhost`/HTTPS. Sempre com **Tentar de novo**.
- Câmera ligada ou desligada com o totem aberto (ex.: o celular conectou no DroidCam) atualiza a lista sozinha.
- A versão gratuita do DroidCam limita a 640x480; para documentos, prefira HD (versão paga, Iriun, Camo ou iVCam).
- Testes: `npm run teste:camera`.

## Visual e navegação

- **Mesma marca do site e do painel:** azul e amarelo/dourado (`azul`, `ouro` e `creme` em `tailwind.config.js`; para outro azul, troque só o `azul`); títulos em Archivo, texto em Roboto, logo em Syne. As fontes vêm dos pacotes `@fontsource/*` (instalados com `npm install`), então funcionam **sem internet**.
- **Ícones em SVG** (`src/Icone.jsx`). Os PNGs antigos de `public/icons` tinham fundo preenchido e apareciam como quadrados sólidos; eles não são mais usados e podem ser apagados.
- **Layout de totem:** a tela ocupa exatamente a altura do monitor, o vídeo da câmera se ajusta ao espaço disponível e a **barra de botões fica sempre visível** embaixo (antes, em telas baixas, botões como "Preciso de ajuda" e "Fotografar agora" ficavam cortados). Funciona em monitor 16:9, totem em pé (1080x1920) e celular.
- **Voltar** em todas as telas do fluxo, até o início. Os passos do topo mostram onde o hóspede está.
- **Inatividade:** após 60 s sem toque aparece "Você ainda está aí?" com contagem de 30 s. Sem resposta, o totem volta ao início e apaga fotos e dados da memória. Não conta durante a leitura do documento nem na tela final (que tem tempo próprio).
- **Erros em português claro:** se a API estiver desligada ou lenta, o hóspede vê "Não consegui falar com o sistema do hotel. Procure a recepção." ou "O sistema demorou demais…", e não "Failed to fetch". Pedidos têm limite de tempo (20 s; 150 s para a leitura do documento; 3 min para a comparação do rosto) e a tela de leitura tem **Cancelar**. Se a sessão do totem vencer, ele entra de novo sozinho.
- **Data de nascimento** com máscara dd/mm/aaaa, e o CPF é conferido pelos dígitos verificadores (só marca "Confira"; não bloqueia o hóspede).

## Rosto "Não verificado" no painel

A comparação do rosto roda **em segundo plano**, logo depois da leitura do documento, enquanto o hóspede confere os dados. O botão "Está tudo certo" só avança quando ela termina (quase sempre já terminou); se passar de 90 s, o totem segue e o resultado aparece no painel quando chegar. O painel mostra **Sem comparação: conferir pessoalmente** numa ficha pendente sem resultado gravado (e **Não verificado** numa ficha já confirmada). Os motivos possíveis:

1. **O hóspede não marcou o aceite de biometria** na primeira tela. Sem aceite não há selfie nem comparação (é o comportamento esperado; a recepção confere pessoalmente).
2. **O serviço facial (porta 8002) não respondeu:** desligado, ainda subindo, ocupado ou com a chave `FACIAL_API_KEY` diferente da da API. O serviço facial compara um par de fotos por vez e põe as outras numa fila (até 100 s), e aquece o modelo ao ligar (1 a 2 minutos; a janela **Servico Facial** mostra "facial aquecido"). Por isso o totem espera até 3 minutos por tentativa e tenta de novo (3 vezes no total, com pausas de 8 s e 25 s) se o serviço estiver ocupado ou subindo. Resposta "demorou demais" (504) ou erro do serviço/da chave (502) **não** é repetida: mandar as fotos de novo só aumentaria a fila. Se a API Java desistir antes do serviço (`FACIAL_TIMEOUT_SECONDS` menor que a espera, como o `60` que estava no `.env`), o serviço continua ocupado e a nova tentativa só recebe "ocupado": mantenha `FACIAL_TIMEOUT_SECONDS=170`.
3. **O consentimento não foi registrado** (erro da API).

Quando a comparação não dá, o hóspede vê na tela final "Não conseguimos comparar o seu rosto. O atendente vai conferir pessoalmente", com uma linha **"Detalhe para a recepção"** que traz o motivo em linguagem para o atendente (por exemplo, "o serviço facial estava ocupado com outras comparações", "o serviço facial demorou demais para responder" ou "o serviço facial não está respondendo (desligado ou iniciando)"). O mesmo texto vai para o console do navegador (F12), com o prefixo `[totem]`. Para a causa técnica, veja também a janela **Servico Facial** (linhas `facial ok`, `facial recusado` ou `facial falha`).

## Campo "inferido" aparece como "Confira"

Quando o OCR não lê o rótulo de um campo e usa uma regra de apoio (por exemplo, o nome que vem entre `<< >>` no verso do RG), o campo é um palpite e a API devolve o motivo em `reviewReasons` (`nome inferido sem rótulo`, `data_nascimento inferido sem rótulo`...). A tela **Conferir** mostra esse campo com o selo **Confira** (amarelo) em vez de **Lido**, e, no caso do nome, explica que ele pode ter sido lido de outro lugar do documento. O selo some assim que o hóspede corrige o valor. Se o OCR não achar nenhuma linha com pista de ser o nome, o nome vem em branco e o hóspede digita.

## Documento lido pela metade

Se o OCR não achar algum campo (por exemplo o CPF, que muitos RGs antigos não trazem), a API não grava nada incompleto e responde `DOCUMENTO_INCOMPLETO`, junto com os campos que **conseguiu ler** (`partial`). O totem abre a tela **Conferir** com esses campos já preenchidos (cada um com "Lido" e o botão Corrigir) e só o que faltou aberto para digitar, com as fotos ao lado e o aviso "Não conseguimos ler: CPF". O hóspede digita o que falta, a ficha é criada pelo caminho normal (`POST /guests` + `POST /fnrh-registrations`) e, se ele aceitou a biometria, a comparação do rosto também é feita. Os dados lidos ficam só na memória do totem e a resposta da API não vai para o cache. Se o OCR não leu nada, todos os campos começam em branco.

## Prova de vida simples (M19)

Quando o hóspede aceita a comparação do rosto, a etapa **Seu rosto** tem duas fotos: a primeira olhando para a câmera e a segunda **de lado** (contagem de **5 segundos** que começa quando a câmera já mostra imagem; a foto sai sozinha, ou na hora em **Tirar agora**). A contagem fica parada enquanto a janela **Trocar câmera** está aberta e recomeça do 5 quando ela fecha. A tela confere o próprio vídeo (e não só o aviso "imagem carregada" da câmera) e conta pelo relógio, então não trava depois de trocar de câmera. O totem envia as duas na comparação (`movementImage`) e a API confere se houve movimento. Se não for confirmado, a coluna **Rosto** do painel mostra "Revisar" e a recepção confere pessoalmente; **ninguém é aprovado nem barrado só por isso**. O botão **Não consigo virar o rosto** pula a segunda foto (por exemplo, para quem tem dificuldade de movimento): a comparação segue sem prova de vida.

Limites: dificulta mostrar uma única foto parada, mas não impede vídeo, máscara ou foto movida na frente da câmera.
