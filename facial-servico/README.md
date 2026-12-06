# Serviço facial (M17)

API em FastAPI que recebe a foto de um documento e uma selfie e responde `compativel`, `revisar` ou `diferente`. Reaproveita a comparação e a decisão de `../facial-prototipo` (uma única cópia do código; o modelo padrão é o **ArcFace**, que foi o melhor na M10). A API Java chama este serviço (veja o README da raiz, seção "Comparação facial (M17)").

Rosto é dado biométrico (LGPD). O serviço lê as imagens **só na memória**, não grava nada em disco e **não registra no log** nenhuma imagem, só o modelo e o resultado. Use apenas fotos suas ou de pessoas que autorizaram.

## Instalação (PowerShell)

Use Python 3.9 a 3.11 (o mesmo do protótipo facial, por causa do TensorFlow/DeepFace):

```powershell
cd facial-servico
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Na primeira vez o DeepFace baixa os modelos (algumas centenas de MB). Para a primeira comparação do dia não ser a lenta, o serviço **aquece ao ligar**: carrega o ArcFace e o detector de rosto (`FACIAL_DETECTOR`) em segundo plano (de 1 a 2 minutos; mais na primeira instalação). `GET /health` mostra `"aquecimento": "em_andamento"` e depois `"pronto"` (ou `"falhou"`, caso em que a primeira comparação carrega o que faltou). Uma comparação que chegar durante o aquecimento **espera na fila**, não é recusada.

## Rodar

```powershell
$env:FACIAL_API_KEY = "uma-chave-sua"      # opcional em localhost, recomendada
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8002
```

**Detector de rosto.** A comparação detecta rostos quatro vezes (documento e selfie, e de novo ao calcular a impressão de cada um), mais a prova de vida. Medido num notebook de 4 núcleos, só com CPU e 7 GB de RAM: o `retinaface` leva de 10 a 14 s por detecção (cerca de 43 s por comparação), o `yunet` leva menos de 0,5 s (comparação inteira em cerca de 0,5 s). Na prova de vida os dois deram índices praticamente iguais (variação dos olhos 0,129 x 0,128; deslocamento 0,187 x 0,196, contra os limites 0,12 e 0,06). Para usar o rápido: `FACIAL_DETECTOR=yunet` e `FACIAL_DETECTOR_RESERVA=retinaface` (o `scripts\ativar-rosto-rapido.bat` faz isso no `.env`; `scripts\desfazer-rosto-rapido.bat` volta ao antigo). Se o `yunet` não achar o rosto em uma das fotos, a comparação (e a leitura da pose na prova de vida) é refeita com o de reserva, que carrega na primeira vez que for preciso, então o caso difícil custa o mesmo que custava antes. Cuidados: as margens 0,85 e 1,15 foram calibradas com o `retinaface`; com um par verdadeiro a razão com o `yunet` foi um pouco menor (0,79 contra 0,84), mas o que importa é nunca dar `compativel` para outra pessoa. Por isso rode `scripts\testar-pessoa-diferente.bat` (foto de alguém que autorizou) antes de ligar e, com mais pares, `avaliar_pares.py --detector yunet` em `facial-prototipo`.

Variáveis opcionais: `FACIAL_MODELO` (padrão `ArcFace`), `FACIAL_DETECTOR` (padrão `retinaface`; `yunet` é muito mais rápido, veja "Detector de rosto" abaixo), `FACIAL_DETECTOR_RESERVA` (detector de reserva, vazio por padrão), `FACIAL_MAX_BYTES` (por imagem, padrão 8 MB), `FACIAL_MAX_CONCURRENT` (padrão 1, o DeepFace é pesado), `FACIAL_ESPERA_SEGUNDOS` (quanto uma comparação espera na fila pela vaga antes de receber 429, padrão 100), `FACIAL_AQUECER` (padrão 1; `0` desliga o aquecimento ao ligar), `FACIAL_DOCS=1` (liga o `/docs`), `FACIAL_MARGEM_COMPATIVEL` e `FACIAL_MARGEM_DIFERENTE` (margens de decisão, padrão 0,85 e 1,15; veja `calibrar_limites.py` em `facial-prototipo`), `FACIAL_VIDA_MIN_OLHOS` e `FACIAL_VIDA_MIN_DESLOCAMENTO` (limites da prova de vida, padrão 0,12 e 0,06).

## Contrato

`POST /comparar` com `Content-Type: application/json`:

```json
{"documento": "<imagem em Base64>", "selfie": "<imagem em Base64>"}
```

Campo opcional `"movimento"`: uma segunda selfie, com o rosto virado (prova de vida simples, M19). Sem ele, nada muda.

As imagens vão em Base64 dentro do JSON (JPEG, PNG, WEBP ou BMP) em vez de multipart, de propósito: o upload multipart pode gravar arquivo temporário no disco. Chave no cabeçalho `X-Api-Key` se `FACIAL_API_KEY` estiver definida.

Resposta **200** (sem cache; as imagens nunca voltam na resposta):

```json
{"resultado": "revisar", "precisa_revisao": true, "modelo": "ArcFace", "razao": 0.93}
```

`razao` é a distância dividida pelo limiar do modelo (até 0,85 é `compativel`; de 0,85 a 1,15, `revisar`; acima, `diferente`). Se não achar rosto em uma das imagens, o resultado é `revisar`, vem um `motivo` (por exemplo, "rosto não detectado em selfie") e não há `razao`. O serviço **nunca reprova sozinho**. `precisa_revisao` é `true` para tudo que não for `compativel`.

### Prova de vida (campo `movimento`)

Com `movimento`, a resposta ganha `"vivacidade": "confirmada"` ou `"nao_confirmada"`. O serviço acha o rosto e os olhos nas duas selfies e confere se (1) é a mesma pessoa e (2) houve movimento da cabeça (a distância entre os olhos em relação ao rosto e o deslocamento dos olhos mudam quando o rosto vira). Se não for confirmada, um `compativel` vira `revisar`, `precisa_revisao` fica `true` e o `motivo` diz o porquê ("prova de vida: não houve movimento entre as duas fotos"). Ela **nunca** transforma `revisar` ou `diferente` em `compativel` e nunca reprova sozinha.

**Limites:** dificulta mostrar uma única foto parada, mas não impede vídeo, máscara nem uma foto movida na frente da câmera. Os limites são um ponto de partida: use `python testar_vivacidade.py frente.jpg virado.jpg` (em `facial-prototipo`, com fotos suas) para ver os índices e ajustar.

Erros, sempre `{"codigo", "mensagem"}`:

| Status | Código | Quando |
| --- | --- | --- |
| 401 | `NAO_AUTORIZADO` | `FACIAL_API_KEY` definida e `X-Api-Key` ausente ou errada |
| 413 | `IMAGEM_GRANDE_DEMAIS`, `CORPO_GRANDE_DEMAIS` | imagem acima do limite ou com pixels demais |
| 415 | `FORMATO_NAO_SUPORTADO` | corpo que não é JSON, ou imagem de formato desconhecido |
| 422 | `CORPO_INVALIDO`, `IMAGEM_VAZIA`, `IMAGEM_INVALIDA`, `IMAGEM_ILEGIVEL` | JSON quebrado, campo ausente, Base64 inválido ou arquivo corrompido |
| 429 | `SERVICO_OCUPADO` | a vaga continuou ocupada por mais de `FACIAL_ESPERA_SEGUNDOS` (antes disso o pedido espera na fila) |
| 500 | `ERRO_INTERNO` | falha inesperada (só o tipo do erro vai para o log) |

## Fila, aquecimento e tempos limite

O serviço compara **um par de fotos por vez**. Quem chega com a vaga ocupada espera a vez (até `FACIAL_ESPERA_SEGUNDOS`) em vez de ser recusado na hora; recusar fazia o check-in perder o resultado do rosto quando uma comparação anterior ainda estava rodando. Além disso, a mesma foto é detectada **uma vez só** por verificação (a selfie era detectada três vezes: na comparação com o documento, na prova de vida e na comparação entre as duas selfies), e o cache dura só a requisição e fica só na memória.

Os tempos precisam caber uns nos outros: o totem espera até 3 minutos, a API Java espera `FACIAL_TIMEOUT_SECONDS` (padrão 170) e o serviço espera na fila até `FACIAL_ESPERA_SEGUNDOS` (padrão 100) mais o tempo da própria comparação. Se a API desistir antes do serviço (como acontecia com `FACIAL_TIMEOUT_SECONDS=60`), o serviço continua ocupado e a nova tentativa do totem só recebe "ocupado". Se a comparação ficar lenta de forma geral, veja a janela **Servico Facial**: a linha `facial esperou a vez ms=...` mostra quanto o pedido ficou na fila e `facial ok ... ms=...` o tempo total. A linha `facial etapas comparacao_ms=... vida_ms=... detector=... modelo=... selfie_bytes=...` separa o tempo da comparação com o documento do da prova de vida (só números, nada pessoal). Para medir neste computador, rode `scripts\medir-desempenho.bat`.

## Testes

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_verificacao test_api
```

`test_verificacao` testa a validação das imagens e a resposta, sem DeepFace. `test_api` testa a API (chave, limites, fila de espera e 429, aquecimento no `/health`, privacidade do log) com a comparação simulada. Os testes da fila, do aquecimento e do cache de detecção ficam em `test_verificacao` e em `facial-prototipo/test_facial.py`, sem DeepFace. Nenhum dos dois precisa baixar modelos. Para ver o DeepFace de verdade, use o passo manual do README da raiz.

## Fora do escopo desta meta

Prova de vida forte (vídeo, profundidade, luz ativa) e o ajuste final dos limites com um conjunto grande de pares. A M19 entrega a prova de vida simples e a ferramenta de calibração; os limites finais dependem de mais pares de fotos autorizadas.
