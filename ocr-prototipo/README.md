# Protótipo OCR: ler CNH, RG e CIN (M09)

Script que lê a foto de um documento e devolve **nome, CPF, data de nascimento e número do documento** em JSON. É um protótipo local, ainda sem ligação com a API Java (isso é a M14 e a M15).

## Documentos de modelos diferentes

CNH antiga, CNH nova, RG de cada estado e a Carteira de Identidade Nacional (CIN) têm layouts diferentes. Por isso o `extrator.py` **não depende da posição dos campos**:

- procura rótulos conhecidos (`NOME`, `NOME E SOBRENOME`, `NOME / NAME`, `DATA NASC.`, `REGISTRO GERAL`, `Nº REGISTRO`...);
- aceita o valor na mesma linha ou na linha de baixo do rótulo;
- se o OCR perder o rótulo, usa regras de apoio (por exemplo, a data mais antiga é o nascimento) e marca o campo como `inferido`;
- **critério rígido para o nome** (`_parece_nome` e `_nome_sem_rotulo`): uma linha só vira nome se **não for cabeçalho** e **tiver pista real**:
  - cabeçalho é reconhecido por palavra (`REPUBLICA`, `SECRETARIA`...; também com letras trocadas, como `REPUBUCA`, ou coladas, como `REPUBLICAFEDERATIVA`), pela **linha inteira parecida com uma frase de cabeçalho** (`DEPUBUCA TEDERAIVADO BNASN` ≈ `REPUBLICA FEDERATIVA DO BRASIL`) e por linhas feitas só de palavras "fracas", que também são sobrenome (`FEDERAL DO BRASIL`); sozinha, a palavra não basta, então `MARIA DO NASCIMENTO` continua valendo;
  - os enfeites que alguns RGs imprimem em volta do nome (`<< EDUARDO BATISTA SILVA >>`, `« »`, `KK`) são ignorados na análise e não entram no valor;
  - sem o rótulo NOME, cada linha com cara de nome ganha pontos: **+5** se vem entre `<< >>`, **+4** se é a última antes de FILIAÇÃO, **+3** se aparece de novo no documento (assinatura). As duas linhas logo depois de FILIAÇÃO são pai e mãe e nunca são o hóspede. Vence a de mais pontos (empate: a que vem primeiro);
  - **sem nenhuma pista e com mais de uma linha possível, o nome fica em branco** e o hóspede digita, em vez de aparecer lixo como se fosse o nome. Com uma única linha possível ela é aceita, marcada como `inferido`, e o totem mostra "Confira";
  - **cabeçalhos com nome de estado** (`ESTADO DE PERNAMBUCO`, `POLÍCIA CIVIL DE PERNAMBUCO`, `GOVERNO DO ESTADO DO CEARÁ`, `INSTITUTO DE IDENTIFICAÇÃO TAVARES BURIL`...) são reconhecidos por frase (os 27 estados em modelos de frase) e por terminar em "DE/DO + estado", mesmo estragados. Um nome de verdade como `Ana Paula Pernambuco` continua valendo, porque só pesa a combinação com "DE/DO". Caso real que motivou isso: no RG de Pernambuco, a palavra `IDENTIFICAÇÃO` estragada pelo OCR (`FIGAÇÃO`) era tomada pelo rótulo FILIAÇÃO, o nome de verdade virava "nome do pai" e a linha `POLÍCIA CIVIL DE PERNAMBUCO` ficava como nome. Agora a linha da FILIAÇÃO é a que mais se parece com ele (não a primeira), e linha com outra palavra de cabeçalho só vale como FILIAÇÃO se estiver bem lida. Numa simulação de 2.000 leituras ruins desse RG, os nomes errados caíram de cerca de 67 para menos de 7;
  - **rótulo NOME pequeno na mesma linha do nome** (RG de Pernambuco): o EasyOCR lê esse rótulo sozinho, num recorte minúsculo, e devolve lixo (`MOMG`, `UNV`) que ia grudado no começo do nome (`MOMG WILLIAN ...`). Duas defesas: o `ocr_motor.py` põe numa linha de cima o primeiro pedaço curto (até 6 caracteres) quando ele é bem menor que o pedaço seguinte e o seguinte parece um nome (3 palavras ou mais, só letras), como nos documentos que trazem o rótulo acima do valor; e o extrator tira do começo do nome a palavra que parece sobra do rótulo (só letras de `NOME` estragado, sem vogal ou terminada em consoante em que nenhum nome termina, ou em maiúsculas com o resto em maiúsculas e minúsculas), desde que o resto continue sendo um nome. Nomes de verdade (`Ana Maria Silva`, `Erick Silva`, `David Luiz da Silva`) não perdem a primeira palavra, e o nome sai como `inferido` ("Confira");
  - **setas `<< >>` do RG mal lidas**: o EasyOCR às vezes lê as setas que enfeitam o nome como letras (`NUM`, `EE`, `CC`, `sam`) e as junta ao nome (`NUM EDUARDO BATISTA SILVA >>`). Quando a linha traz as marcas, só vale o texto **entre** elas, e o de fora só é descartado se tudo for sobra (até 3 letras, ou até 5 em minúsculas ao lado de um nome em maiúsculas); se falta uma das marcas, a sobra curta daquele lado é tirada. Nomes curtos de verdade (`ANA`, `LEO`, `IVO`, `JR`) ficam, e linhas como `FILIAÇÃO << PAI >>` continuam sem virar nome. Também cai a letra solta que fica no lugar de uma das duas setas quando a outra veio pela metade (`<e EDUARDO BATISTA SILVA >>`, lido no tablet como `E EDUARDO BATISTA SILVA`): uma letra sozinha, colada à marca que sobrou, não é nome;
  - o OCR ainda pode errar demais uma linha de cabeçalho a ponto de ela passar por nome (limite do que se consegue só com texto), por isso um nome `inferido` sempre vai para revisão;
- **data de nascimento só com dono certo**: cada data é ligada ao rótulo que a acompanha, na mesma linha (`DATA DE NASCIMENTO 17/08/2005`) ou na linha de cima (rótulos numa linha e valores na outra, casados pela ordem quando há vários). Datas de **expedição, emissão, validade, 1ª habilitação e de certidão de origem** (`CN`, `CART.`) nunca valem como nascimento, nem as que dividem a linha com o número do RG. Sem o rótulo de nascimento, vale a data mais antiga das que sobram e só se a pessoa tiver 16 anos ou mais; se só restar a de expedição, o nascimento fica em branco e o hóspede digita (no RG de Pernambuco o verso traz a expedição, o nascimento e a data do registro na certidão);
- **CPF lido com tolerância e conferido pelos dígitos verificadores**: aceita espaço, vírgula ou ponto no lugar do hífen, pontuação perdida e letras parecidas com dígito (`O`→0, `I`→1, `S`→5, `B`→8...). Se o CPF lido não fecha, o extrator tenta trocar as letras (ou **um** dígito por outro que o OCR costuma confundir, como 8↔6 e 1↔7) e só aceita a correção quando ela é a **única** que fecha; nesse caso o campo sai como `inferido` e o totem mostra "Confira". Na CNH nova, `CPF  Nº REGISTRO` traz os dois números lado a lado na mesma linha (e o OCR chegou a ler o rótulo CPF como `PI`): o CPF é o que fecha nos dígitos verificadores, o outro é o registro. Embaixo de `Nº REGISTRO` sozinho, o número é o registro, não o CPF. Um símbolo (`+`, `*`) no lugar de **um** dígito que o OCR não leu (`100.537,.71+-60`, o 4 saiu como `+`) vale como dígito desconhecido: o CPF só é aceito se **um único** valor para ele fechar os dígitos verificadores (sai como `inferido`, "Confira"); com dois símbolos, ou sem valor que feche, não há CPF e nada é inventado. Isso vale só para o CPF, não para o RG nem para o registro da CNH;
- **data de nascimento e número do documento também toleram erro de leitura**: letras no lugar de dígitos, espaço ou vírgula no lugar da barra. Data com 8 dígitos sem barras (`27101979`) só vale ao lado do rótulo de nascimento e sempre como `inferido`. Número de CNH que não tem 11 dígitos e RG fora do formato `12.345.678-9` (sinal de que um dígito se perdeu) saem como `inferido`;
- **leituras ruins do nome**: rótulos mal lidos (`DAIA DE NASCIMENTO`, `DATA, LOCAL E UF DE NASCIMENTO`, `ATA EMERSSAO`) e cidades (`BELO HORIZONTE MG`) não viram nome, mas sobrenomes como `Davi Nascimento` e `Maria do Nascimento` continuam valendo; `FILIAÇÃO` lida como `FRACAO`, `PRIACAO` ou `FIL ACAO` ainda separa os pais do hóspede; nome colado ao rótulo da coluna do lado (`FELIPE DA SILVA IDENTIDADE`) é cortado; linha com minúsculas embaralhadas perde para uma linha limpa; e um nome do rótulo `NOME` com pedaços de uma ou duas letras sai como `inferido`;
- valida os dígitos do CPF;
- qualquer campo ausente, inferido ou com CPF inválido faz o resultado sair com `"precisa_revisao": true`, para o recepcionista conferir.

**Pré-processamento (M14).** Antes do OCR a imagem é reduzida se passar de 3200 px de largura (menos memória), ampliada se tiver menos de 1800 px, **endireitada** quando o texto está inclinado até 10 graus, passa para cinza, tira ruído e ganha contraste. Em um teste com 3 documentos fictícios girados em -9, -6, 6 e 9 graus (12 imagens, 48 campos, Tesseract), o resultado foi 35/48 sem endireitar e 48/48 com o endireitamento. Nas 10 imagens padrão continuou 40/40.

**Montagem das linhas (`ocr_motor.py`).** O EasyOCR devolve pedaços de texto soltos, cada um com posição e altura, e o `_montar_linhas` os junta em linhas. Um pedaço entra na linha quando a faixa vertical dele (y ± altura/2) cobre pelo menos metade da faixa mais estreita entre ele e a linha, que é representada pela mediana dos pedaços que ela já tem. Antes só contava a distância entre os centros, e a borda do plástico do RG, lida como `1` e alta como duas linhas, colava o rótulo DATA DE NASCIMENTO, a data e a linha do documento de origem numa só: a data ficava com o rótulo `CART.` e o nascimento sumia (RG do Eduardo, detecção em 1600 px). Com a sobreposição, um rótulo pequeno na altura de um valor grande continua junto dele, e numa simulação de inclinação (até 1,7 grau) e tremor sobre leituras reais o acerto dos quatro campos subiu de cerca de 90% para 99%.

**Tipo do documento.** A sigla `CNH` sozinha é pista fraca: o verso do RG lista os documentos apresentados (título de eleitor, CPF, PIS, CNH...) e, em duas das quatro configurações testadas, o OCR leu essa palavra, o RG virou CNH e o número do RG ficou em branco. Agora só a palavra HABILITAÇÃO decide sozinha; a sigla só vale se o texto não trouxer REGISTRO GERAL nem CARTEIRA DE IDENTIDADE (mesmo estragados pelo OCR). Um RG com pontos (`11.102.602`) ao lado de um pedaço de outro número também não vira "registro de CNH" quando o tipo não é reconhecido.

**Teste com OCR de verdade (Tesseract).** Além das 10 imagens do gerador, os 6 modelos (RG de Pernambuco com `<< >>`, RG com rótulos em cima ou na mesma linha, CNH nova e antiga, CIN) foram desenhados como imagem, degradados como foto de webcam (inclinação, redução, desfoque, JPEG ruim) e lidos pelo Tesseract. Foto boa: **100%** nos 4 campos. Foto pequena e borrada (texto com ~10 px): CPF, nascimento e número **91%**, nome 62–65%; o que não acerta fica em branco ou como `inferido` ("Confira"), e **nenhum valor errado saiu como se estivesse certo**. O EasyOCR não foi medido nesse teste.

**Leituras reais como teste (`test_leituras_reais.py`).** `caixas_easyocr_anonimizadas.json` guarda o que o EasyOCR devolveu para fotos reais de dois RGs de Pernambuco em quatro configurações (imagem empilhada com a detecção em 1600, 2000 e 2560 px, e frente e verso separados), com os dados pessoais trocados por fictícios; posições, alturas, confianças e o ruído da leitura são os originais. O teste exige os quatro campos certos em todas elas e que uma foto levemente torta continue certa. Foi com essas leituras que apareceram os erros descritos acima, que os testes com frases inventadas não pegavam. Para acrescentar uma leitura: rode `scripts\diagnosticar-leitura.bat`, troque os dados pessoais (mesmo formato, CPF válido) e inclua no JSON; nunca ponha ali uma leitura com dados de verdade.

**Ver o que o OCR leu de verdade.** Quando um campo não é lido, as linhas que o OCR devolveu mostram o motivo. Rode `scripts\depurar-ocr.bat` (cria o `ocr-prototipo/amostras/DEPURAR.txt`; rode de novo para desligar e apagar tudo) e reinicie o serviço: a cada leitura ele grava as linhas em `ocr-prototipo/amostras/ultima-leitura.txt` (sobrescreve) e guarda em `ocr-prototipo/amostras/capturas/` (as 12 últimas) a **imagem exata que chegou** (no totem, frente e verso empilhados), com um `.txt` de mesmo nome ao lado: campos tirados, linhas lidas, `OCR_CANVAS_SIZE` em uso e tempos. Tudo isso traz dados pessoais do documento: é opt-in, a pasta é ignorada pelo git, use só com documento de teste e desligue depois. Sem o `DEPURAR.txt` nada é gravado. Fora do serviço, `python ler_documento.py foto.jpg --texto` mostra as mesmas linhas.

**Diagnóstico da leitura.** Para saber *por que* um campo falhou, e não só qual, rode `scripts\diagnosticar-leitura.bat` (pare o sistema antes; leva alguns minutos). Com as fotos `<nome>_frente` e `<nome>_verso` de `ocr-prototipo/amostras/` ele monta a mesma imagem que o totem envia (frente em cima, verso embaixo, JPEG com qualidade 90) e lê em quatro configurações: empilhada com a detecção de texto em 1600, 2000 e 2560 px (`OCR_CANVAS_SIZE`: o EasyOCR limita o lado maior da imagem nessa etapa e a imagem empilhada é bem comprida, então 1600 encolhe a detecção para cerca de 60%) e frente e verso lidos separados. O relatório `medir-leitura.txt` (ignorado pelo git; traz dados do documento) mostra, para cada configuração, o tempo, os quatro campos, as linhas devolvidas e cada pedaço de texto com posição, altura e confiança; com um `<nome>_esperado.json` (`nome`, `cpf`, `data_nascimento` no formato AAAA-MM-DD e `numero_documento`; vale só o que estiver no arquivo) diz também quais campos acertou e quais errou. Para repetir a leitura exata do totem, ligue o `scripts\depurar-ocr.bat`, faça o check-in e rode `scripts\diagnosticar-leitura.bat --capturas 2 --como meu_rg` (as duas últimas capturas, conferidas com `meu_rg_esperado.json`); `--imagem foto.jpg` lê uma imagem que já está pronta.

Limitações conhecidas: o número do documento na CIN é o CPF quando não há RG impresso; documentos girados em 90 graus, muito escuros ou com reflexo não são tratados; poucos documentos reais foram testados (dois RGs de Pernambuco); os outros modelos só com documentos fictícios e com o Tesseract.

## Instalação (PowerShell)

```powershell
cd ocr-prototipo
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Se o PowerShell bloquear o `Activate.ps1`, rode antes `Set-ExecutionPolicy -Scope Process Bypass`.

**Alternativa com Tesseract:** instale o programa (versão para Windows da UB Mannheim) marcando o idioma *Portuguese*, depois `$env:TESSERACT_CMD = "C:\Program Files\Tesseract-OCR\tesseract.exe"` e use `--motor tesseract`.

## Uso

```powershell
python gerar_documentos_ficticios.py            # cria 10 imagens fictícias em amostras/
python ler_documento.py amostras\cnh_nova_limpo.png
python ler_documento.py amostras\rg_b_foto.jpg --texto     # mostra também o texto lido
python ler_documento.py amostras\cin_limpo.png --formato api   # corpo do POST /api/v1/guests
python avaliar_ocr.py                           # tabela de acertos por imagem
python -m unittest -v                           # testes do extrator e do pré-processamento
python medir_tempo.py                           # onde o tempo vai neste computador (leva alguns minutos)
python medir_tempo.py --canvas --frente f.jpg --verso v.jpg [--esperado esperado.json]   # dá para reduzir a imagem da detecção (OCR_CANVAS_SIZE)?
```

`medir_tempo.py` monta uma imagem como a do totem (frente e verso empilhados), separa o tempo de carregar o EasyOCR, de preparar a imagem e de ler o texto (detecção e reconhecimento) e testa variantes mais leves (sem o filtro de ruído, `canvas_size` menor), dizendo se os campos lidos continuam iguais. Imprime só tempos e "igual/DIFERENTE", nunca valores lidos. O jeito mais simples de rodar é o `scripts\medir-desempenho.bat`, que também registra CPU, memória e plano de energia.

Para colar uma foto sua nos documentos fictícios (e usar na comparação facial, M10): `python gerar_documentos_ficticios.py --foto minha_selfie.jpg`.

## Resultados

Anote aqui, para o relatório (campos corretos de 4 por imagem):

| Motor | Imagens | Campos corretos | Observações |
| --- | --- | --- | --- |
| Tesseract | 10 fictícias | 40/40 | imagens geradas pelo próprio gerador, usadas para ajustar o extrator: mostra que o código funciona, não que o OCR é perfeito |
| EasyOCR | | | |

## Como adicionar um modelo novo de documento

1. Fotografe ou monte um documento **fictício** com o novo layout.
2. Rode `python ler_documento.py imagem --texto` e veja o que o OCR leu.
3. Copie as linhas para um teste novo em `test_extrator.py` (só com dados fictícios) e ajuste os rótulos no `extrator.py` até o teste passar.

## Privacidade

Use **só documentos fictícios**. Os CPFs gerados são calculados por algoritmo para teste e podem coincidir por acaso com CPFs reais: não use fora destes testes. As imagens ficam fora do GitHub (`.gitignore`).
