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
- **Três indicadores ao vivo:** **Luz** (nem escuro nem estourado), **Foco** (nitidez) e **Firme** (sem tremer). Uma mensagem diz o que ajustar.
- **Captura automática:** com tudo certo por cerca de 1,5 s, o totem fotografa sozinho (a barra de progresso enche). O botão **Fotografar agora** sempre funciona.
- Depois da foto, o hóspede confirma se está legível ou tira outra.
- **Frente e verso viram uma imagem só** (frente em cima, verso embaixo) antes do envio, então a API e o OCR não mudaram. Nas 10 imagens fictícias do projeto, juntar um verso com texto não alterou nenhum campo lido. A comparação do rosto usa só a frente.
- Os limites de luz, foco e firmeza estão em `src/qualidade.js` e foram calibrados com documentos fictícios. Se a captura automática disparar cedo demais ou nunca disparar na câmera do totem, ajuste só os números de `LIMITES`. Teste com `npm run teste:qualidade`.

## Como o totem fala com o painel
Eles não se chamam direto: os dois usam a API. O totem cria a ficha (`POST /fnrh-registrations/from-document`) e, se houver aceite, registra o consentimento facial e chama `face-check`. O painel lista as fichas (atualiza a cada 10 s) e a recepção confirma (`POST /{id}/confirm`). O totem consulta a ficha a cada 5 s (`GET /fnrh-registrations/{id}`) e muda a tela quando o status vira `CONFIRMED`.

## Como rodar
Use o `iniciar-tudo.ps1` da raiz do projeto, ou manualmente:
1. API Java em `localhost:8080`, o serviço de OCR em `127.0.0.1:8001` e o serviço facial em `127.0.0.1:8002`, com as chaves iguais às da API.
2. No painel (perfil Administrador), crie em **Usuários** um usuário com o perfil **Totem**. Crie também um hotel.
3. Neste projeto: `copy .env.example .env` e preencha o usuário e a senha do totem. Não use o `admin` nem um Recepcionista.
4. `npm install` e `npm run dev` (no PowerShell, se o `npm` for bloqueado, use `npm.cmd`). Abra **http://localhost:5174** (a câmera só funciona em `localhost` ou HTTPS) e permita a câmera.

## Limites desta versão
- **Credenciais no navegador:** as variáveis `VITE_*` vão para o código que o navegador baixa. Por isso o usuário deve ter o perfil **Totem**, que na API só cria a estadia, o hóspede e a ficha, lê o hotel, registra o consentimento, compara o rosto e consulta a situação da ficha. Ele não lista, não apaga e não confirma nada. Mesmo assim, troque a senha do totem se ela vazar.
- **"Preciso de ajuda" não avisa a recepção:** só liga o atendimento assistido (o hóspede ainda lê e aceita a autorização). O aviso ao painel precisa de uma rota nova na API.
- **A estadia é criada pelo totem** (chegada hoje, pelo número de noites). Com a M20 (hotel simulado), ela virá da reserva.
- Se a leitura falhar e o hóspede desistir, a estadia criada fica sem ficha.
- Não testado com documentos e câmeras reais: os limites do scanner e a leitura de frente e verso foram validados só com imagens fictícias e câmera simulada. Faça um teste com a câmera do totem e ajuste os limites se precisar.
- **Duplicidade:** o mesmo hóspede lido duas vezes cria dois cadastros (limite da M15).
- A comparação facial ainda não tem prova de vida nem limites calibrados (M19).
- As fotos ficam só na memória do navegador e são liberadas ao enviar, ao terminar ou após 90 s sem toque.
- Use **só documentos fictícios** e fotos suas ou de quem autorizou nos testes.

## Câmera do celular (DroidCam) ou outra câmera

- O totem abre a câmera traseira/padrão; se a câmera recusar a resolução pedida (comum em câmeras virtuais), ele tenta pedidos mais simples até funcionar.
- Com mais de uma câmera instalada aparece o botão **Trocar câmera**; a escolha fica lembrada neste navegador.
- Se a imagem vier lisa (tela verde/preta) por ~3 s, o scanner avisa "A câmera não está enviando imagem".
- DroidCam: abra o DroidCam Client, conecte ao celular e confira a prévia **antes** de abrir o totem; feche outros programas que usem a câmera. A versão gratuita limita a 640x480; para documentos prefira resolução HD (versão paga, Iriun, Camo ou iVCam).
- Teste unitário: `npm run teste:camera`.

## Documento lido pela metade

Se o OCR não achar algum campo (por exemplo o CPF, que muitos RGs antigos não trazem), a API não grava nada incompleto e responde `DOCUMENTO_INCOMPLETO`. O totem então abre a tela **Conferir** em modo digitação, com as fotos ao lado e o aviso "Não conseguimos ler: CPF, número do documento". O hóspede digita os dados, a ficha é criada pelo caminho normal (`POST /guests` + `POST /fnrh-registrations`) e, se ele aceitou a biometria, a comparação do rosto também é feita. A API não devolve os campos que o OCR conseguiu ler, por isso todos os campos começam em branco.

## Prova de vida simples (M19)

Quando o hóspede aceita a comparação do rosto, a etapa **Seu rosto** tem duas fotos: a primeira olhando para a câmera e a segunda **de lado** (contagem de 3 segundos, a foto sai sozinha). O totem envia as duas na comparação (`movementImage`) e a API confere se houve movimento. Se não for confirmado, a coluna **Rosto** do painel mostra "Revisar" e a recepção confere pessoalmente; **ninguém é aprovado nem barrado só por isso**. O botão **Não consigo virar o rosto** pula a segunda foto (por exemplo, para quem tem dificuldade de movimento): a comparação segue sem prova de vida.

Limites: dificulta mostrar uma única foto parada, mas não impede vídeo, máscara ou foto movida na frente da câmera.
