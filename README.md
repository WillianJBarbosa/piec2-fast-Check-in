# Fast Check-in

Backend para apoiar o check-in hoteleiro, baseado no escopo do documento **Definição Ideia PIEC 2**.

O sistema deverá permitir a leitura assistida de RG/CNH, a confirmação dos dados da Ficha Nacional de Registro de Hóspedes (FNRH) e, em uma fase posterior, verificações faciais. O objetivo desta entrega inicial é estabelecer o backend em incrementos pequenos e revisáveis. Não há processamento de documentos, imagens ou biometria nesta etapa.

## Arquitetura planejada

- **Java 17 + Spring Boot:** API principal, regras de negócio, persistência e integrações hoteleiras.
- **Python + FastAPI:** serviço isolado de visão computacional/OCR, integrado à API Java somente quando suas interfaces e controles estiverem definidos.
- **Frontend web/totem:** fase posterior; não faz parte do escopo desta entrega.

O backend Java será a fonte de verdade dos registros de check-in. O serviço Python deverá receber apenas o necessário para a tarefa de visão, sem assumir a persistência do domínio hoteleiro.

## Como rodar tudo (Windows)

Pré-requisitos: JDK 17, Maven 3.9 ou superior, Node.js, Python 3.9 a 3.11 e PostgreSQL (com o banco `fast_checkin` criado). Os ambientes Python de `ocr-servico/` e `facial-servico/` são criados como nos README de cada pasta.

- **`iniciar.bat`** (dois cliques): sobe a API, o OCR, o serviço facial, o PMS simulado, o painel, o totem e o site. Na primeira vez cria o `.env` (só no seu computador, fora do GitHub) com chaves aleatórias.
- **`iniciar-tablet.bat`**: o mesmo, com o totem em HTTPS para o tablet ou o celular conseguirem abrir a câmera.
- **`parar.bat`**: encerra tudo.
- **`scripts/`**: os outros atalhos (criar ou redefinir usuário do painel, medir desempenho, ligar o OCR e o rosto rápidos, depurar a leitura do documento). A lista está em [`scripts/README.md`](scripts/README.md).

## Estrutura do repositório

| Pasta ou arquivo | O que é |
| --- | --- |
| `src/`, `pom.xml` | API Java (Spring Boot): regras de negócio, banco, login, consentimento e auditoria |
| `ocr-servico/` | Serviço FastAPI que lê o documento (porta 8001) |
| `facial-servico/` | Serviço FastAPI que compara o rosto e faz a prova de vida (porta 8002) |
| `ocr-prototipo/`, `facial-prototipo/` | Código de leitura do documento e de comparação do rosto (os serviços usam esta cópia), com os testes e as ferramentas de medição |
| `pms-simulado/` | Sistema de hotel de mentira, para demonstrar o envio da FNRH (porta 8003) |
| `painel-fast-checkin/` | Painel da recepção, em React (porta 5173) |
| `totem-fast-checkin/` | Totem de autoatendimento do hóspede, em React (porta 5174) |
| `site-fast-checkin/` | Site de apresentação, em React (porta 5175) |
| `scripts/` | Atalhos de um clique para Windows (`.bat` e `.ps1`) |
| `iniciar.bat`, `iniciar-tablet.bat`, `parar.bat` | Ligar e desligar tudo |
| `.env.example`, `docker-compose.yml` | Modelo das configurações e PostgreSQL opcional com Docker |

## Etapas e pontos de commit

Cada etapa deve terminar com revisão e testes antes de ser commitada. As fases abaixo são sequenciais; a fase facial depende de uma revisão específica de privacidade, segurança e qualidade.

| Etapa | Escopo | Situação |
| --- | --- | --- |
| 1. Fundação da API | Projeto Spring Boot, endpoint de saúde versionado e teste HTTP | Validada: `mvn test` (1 teste) e endpoint respondendo `UP` |
| 2. Domínio e persistência | Modelos de hotel, hóspede, estadia/check-in e FNRH; banco relacional e migrações | Implementada; testes com H2 passaram |
| 3. Segurança e privacidade | Autenticação/autorização, consentimento/base legal, auditoria, retenção e proteção de dados | Em andamento: login JWT e perfis (M12) e consentimento, auditoria e retenção (M13) implementados |
| 4. Documentos e OCR | Recebimento controlado de RG/CNH, contrato com serviço FastAPI, OCR e revisão humana | Em andamento: protótipo (M09), serviço FastAPI `ocr-servico/` (M14) e integração com a API Java com revisão humana (M15) |
| 5. Validação facial | Prova de vida e comparação facial, condicionadas à avaliação de risco, dados apropriados e validação de desempenho | Em andamento: protótipo (M10) e serviço FastAPI `facial-servico/` integrado à API Java (M17); falta a prova de vida e o ajuste dos limites (M19) |
| 6. Integração hoteleira | Integração REST idempotente com faturamento/gestão do hotel e tratamento de falhas | Planejada |
| 7. Operação e qualidade | Testes ponta a ponta, observabilidade, limites de carga, implantação e endurecimento operacional | Planejada |
| 8. Frontend | Fluxo simplificado do hóspede e painel de auditoria do recepcionista | Fora do backend atual |

### Critério para avançar

Implemente e valide uma etapa por vez. Revise o diff, atualize esta tabela e só então crie o commit correspondente. Evite misturar alterações de etapas diferentes no mesmo commit.

## Privacidade e dados de treinamento

RG, CNH, imagens faciais e templates biométricos são dados pessoais de alto impacto. Não use documentos ou rostos reais em testes, exemplos, logs ou commits. Até a etapa de visão, use dados sintéticos. Antes de qualquer coleta/treinamento real, defina finalidade, base legal e transparência com apoio responsável, minimização, controle de acesso, criptografia, retenção/exclusão e um processo de avaliação de riscos e vieses. Não armazene imagens ou templates por padrão.

## Etapa 1: executar

Requisitos: JDK 17 e Maven 3.9 ou superior.

```powershell
mvn test
mvn spring-boot:run
```

Com a aplicação em execução, consulte `GET http://localhost:8080/api/v1/health`. A resposta `{"status":"UP"}` indica somente que a aplicação web iniciou; não verifica banco de dados ou serviços externos, que ainda não existem nesta etapa.

## Etapa 2: persistência local

Requisitos: JDK 17 ou superior, Maven 3.9 ou superior e PostgreSQL disponível. Os testes usam H2 em memória; não precisam iniciar o PostgreSQL.

Configure as variáveis no PowerShell antes de iniciar a aplicação. O banco `fast_checkin` e o usuário informado precisam existir; o Flyway cria as tabelas e controla as versões do esquema.

```powershell
$env:DB_URL = "jdbc:postgresql://localhost:5432/fast_checkin"
$env:DB_USERNAME = "fast_checkin"
$env:DB_PASSWORD = "sua-senha-local"

$keyBytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($keyBytes)
$env:PERSONAL_DATA_ENCRYPTION_KEY = [Convert]::ToBase64String($keyBytes)

mvn test
mvn spring-boot:run
```

Não versione a senha nem a chave. Guarde a chave gerada de forma segura e reutilize a mesma chave ao reiniciar: sem ela, os dados pessoais já cifrados não podem ser recuperados. Os testes de persistência verificam as migrações, as relações hotel/hóspede/estadia e a cifragem autenticada dos dados do hóspede. Os testes não substituem validação contra uma instância PostgreSQL real.

Os endpoints administrativos exigem login (veja a seção **Autenticação e perfis**). Use-os só localmente e com dados sintéticos.

### PostgreSQL com Docker (opcional)

Se você tem Docker, o arquivo `docker-compose.yml` sobe um PostgreSQL 16 já com o banco e o usuário `fast_checkin`:

```powershell
$env:DB_PASSWORD = "sua-senha-local"
docker compose up -d
```

Use a mesma senha em `DB_PASSWORD` ao iniciar a aplicação. As variáveis de ambiente estão listadas em `.env.example`.

A migração `V1` foi executada em um PostgreSQL 16 real e as regras do banco foram conferidas: nome de hotel único, saída depois da chegada, chaves estrangeiras e FNRH única por hóspede e estadia.

## Endpoints administrativos (CRUD)

Todos usam JSON e o prefixo `/api/v1`. Cada recurso tem `POST`, `GET` (lista), `GET /{id}`, `PUT /{id}` e `DELETE /{id}`.

| Recurso | Rota | Corpo para criar |
| --- | --- | --- |
| Hotel | `/hotels` | `{"name": "Hotel de Teste"}` |
| Hóspede | `/guests` | `{"fullName", "cpf" (11 dígitos), "dateOfBirth", "documentType" (RG ou CNH), "documentNumber", "consentAccepted": true}` (o consentimento é obrigatório só no cadastro) |
| Estadia | `/stays` (filtro `?hotelId=`) | `{"hotelId", "arrivalDate", "departureDate"}` |
| FNRH | `/fnrh-registrations` | `{"stayId", "guestId"}`; `PUT` altera só o `status` (`PENDING` ou `CONFIRMED`); `POST /{id}/confirm` confirma depois da conferência; `POST /from-document` cria a partir da foto (veja abaixo) |

Respostas de erro seguem `{"status", "error", "message", "details"}`: **400** dados inválidos, **404** não encontrado, **409** duplicado ou em uso (por exemplo, apagar um hotel que tem estadias), **422** falta consentimento do hóspede.

As respostas de hóspede nunca trazem o texto cifrado e mostram CPF e número do documento mascarados.

Exemplo no PowerShell, com a aplicação rodando e o `$headers` da seção **Autenticação e perfis**:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/v1/hotels -Headers $headers `
  -ContentType "application/json" -Body '{"name":"Hotel de Teste"}'
Invoke-RestMethod http://localhost:8080/api/v1/hotels -Headers $headers
```

## Autenticação e perfis

A API usa login com token JWT. Só `GET /api/v1/health` e `POST /api/v1/auth/login` são públicos: sem token a resposta é **401**, e com o perfil errado é **403**.

| Perfil | Pode |
| --- | --- |
| `ADMIN` | tudo: hotéis, usuários, hóspedes, estadias e FNRH |
| `RECEPCIONISTA` | consultar hotéis e operar hóspedes, estadias e FNRH; não cria hotel nem gerencia usuários |
| `TOTEM` | autoatendimento (M18): lê hotéis, cria estadia, hóspede e ficha (inclusive pela foto do documento), registra o consentimento, compara o rosto, atualiza o hóspede que acabou de criar e consulta a situação de uma ficha pelo id. **Não** lista, apaga nem confirma nada, e não acessa usuários, auditoria nem retenção. As credenciais do totem ficam no navegador, por isso use este perfil e não o de recepcionista |

Variáveis novas (veja `.env.example`). Sem `JWT_SECRET` a aplicação **não inicia**.

```powershell
$keyBytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($keyBytes)
$env:JWT_SECRET = [Convert]::ToBase64String($keyBytes)

$env:ADMIN_USERNAME = "admin"
$env:ADMIN_PASSWORD = "escolha-uma-senha-com-8-ou-mais-caracteres"
mvn spring-boot:run
```

O `ADMIN_USERNAME` e o `ADMIN_PASSWORD` criam o primeiro administrador na inicialização, apenas quando a tabela de usuários está vazia. Depois disso, o ADMIN cadastra os demais pelo `POST /api/v1/users`. A senha é guardada como hash BCrypt e nunca aparece nas respostas nem nos logs.

Entrar e usar o token:

```powershell
$login = Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/v1/auth/login `
  -ContentType "application/json" -Body '{"username":"admin","password":"a-senha-do-admin"}'
$headers = @{ Authorization = "Bearer $($login.accessToken)" }

Invoke-RestMethod http://localhost:8080/api/v1/hotels -Headers $headers
Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/v1/users -Headers $headers `
  -ContentType "application/json" `
  -Body '{"username":"recepcao","password":"senha-da-recepcao-1","role":"RECEPCIONISTA"}'
```

`DELETE /api/v1/users/{id}` desativa o usuário (ele deixa de conseguir entrar). O token vale 60 minutos (`JWT_TTL_MINUTES`). Guarde o `JWT_SECRET` com o mesmo cuidado da chave de criptografia: se ele mudar, os tokens antigos deixam de valer.

### Cadastro pelo site (M21)

O site (`site-fast-checkin`) tem o fluxo **Criar conta → Plano → Pagamento → Entrar no painel**. A conta só é criada na API quando o pagamento (simulado) termina, por um endpoint **aberto** (sem token):

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/v1/auth/signup -ContentType "application/json" `
  -Body '{"fullName":"Maria da Silva","email":"maria@exemplo.com","username":"maria.silva","password":"senha-segura-1","plan":"mensal","acceptedTerms":true}'
```

- Resposta **201** com `{"username","role","plan"}` (nunca a senha nem o hash). **409** se o usuário ou o e-mail já existe, **400** se algum dado é inválido (plano diferente de `mensal`, `semestral` ou `anual`, senha com menos de 8 caracteres, aceite ausente) e **403** se o cadastro está desligado.
- **O perfil nunca vem do pedido.** É sempre o configurado em `SIGNUP_ROLE`: `RECEPCIONISTA` por padrão (opera hóspedes, estadias e fichas; não gerencia usuários nem vê a auditoria). `ADMIN` só se você configurar, e então qualquer pessoa que se cadastrar vira administradora. `SIGNUP_ENABLED=false` desliga o cadastro público.
- **Nenhum dado de cartão chega à API:** o formulário de cartão só valida e guarda na memória do navegador; a API recebe apenas o plano. O pagamento é simulado: nada é cobrado, e uma cobrança real exigiria um gateway com confirmação do servidor.
- Atenção: o sistema ainda não separa os dados por hotel. Quem se cadastra entra no painel e enxerga os hóspedes e fichas cadastrados. Para uso com dados reais, é preciso separar por hotel ou aprovar cada conta antes de ativar.
- O cadastro grava nome, e-mail e plano na tabela `app_users` (migração V10); os usuários criados pelo painel ou pelo `scripts\criar-usuario.bat` ficam com esses campos vazios.

## Privacidade (LGPD): consentimento, auditoria e retenção

**Consentimento.** Cadastrar um hóspede exige `"consentAccepted": true`; sem ele a resposta é **422** e nada é gravado. O cadastro registra o consentimento de `CHECKIN_FNRH` com data e usuário. Criar uma FNRH também exige consentimento ativo (**422** caso contrário). Outros consentimentos, por finalidade (`CHECKIN_FNRH`, `BIOMETRIA_FACIAL`):

| Ação | Rota |
| --- | --- |
| Conceder | `POST /api/v1/guests/{id}/consents` com `{"purpose": "BIOMETRIA_FACIAL"}` |
| Listar (com histórico) | `GET /api/v1/guests/{id}/consents` |
| Revogar | `DELETE /api/v1/guests/{id}/consents/BIOMETRIA_FACIAL` |

Revogar não apaga a linha: guarda a data da revogação como prova.

**Auditoria.** Toda leitura, criação, alteração e remoção de dados de hóspede, e toda concessão e revogação de consentimento, gera um registro com quem, o quê, qual hóspede e quando. O registro guarda só identificadores, nunca dados pessoais, e é gravado em transação própria: se a gravação falhar, a operação não entrega o dado. Consulta, só para ADMIN: `GET /api/v1/audit?guestId=<id>&limit=100`.

**Retenção.** Passado o prazo (`RETENTION_DAYS`, padrão 1825) desde o cadastro e sem estadia recente, o hóspede é anonimizado: os dados pessoais são apagados de forma irreversível, os consentimentos são revogados e o evento `ANONYMIZE` entra na auditoria. A rotina roda todo dia às 3h (`RETENTION_CRON`) e o ADMIN pode disparar com `POST /api/v1/privacy/retention/run`. O prazo padrão é só um ponto de partida do projeto: o valor real deve vir da política do hotel e de orientação jurídica.

```powershell
Invoke-RestMethod http://localhost:8080/api/v1/audit -Headers $headers
Invoke-RestMethod -Method Post http://localhost:8080/api/v1/privacy/retention/run -Headers $headers
```

## Check-in pela foto do documento (M15)

A API chama o serviço de OCR (`ocr-servico/`, M14) e cria o hóspede e a FNRH **pendente**, para o recepcionista conferir antes de confirmar. A decisão final é sempre humana.

`POST /api/v1/fnrh-registrations/from-document?stayId=<id>&consentAccepted=true`: o corpo são os **bytes da imagem** (`Content-Type: image/jpeg`, `image/png`, `image/webp` ou `image/bmp`), sem multipart, para nada ir para o disco. Funciona para ADMIN e RECEPCIONISTA.

1. **Consentimento primeiro.** Sem `consentAccepted=true` a resposta é **422** e a imagem nem é enviada ao OCR.
2. A API envia a imagem ao serviço (`OCR_URL`, `OCR_API_KEY`), lê o resultado e valida os cinco campos (nome, CPF com 11 dígitos, data de nascimento no passado, tipo e número do documento).
3. Se o OCR não leu algum campo, a resposta é **422 `DOCUMENTO_INCOMPLETO`** com os campos que faltaram e **nada é gravado**. A resposta também traz, em `partial`, os campos que **foram** lidos (`fullName`, `cpf`, `dateOfBirth`, `documentType`, `documentNumber`), para o totem pré-preencher e o hóspede digitar só o que falta; é a única resposta de erro com dado pessoal, vai só a quem enviou o documento, com `Cache-Control: no-store`, e nunca entra em mensagem nem em log. Fotografe de novo ou cadastre o hóspede manualmente em `POST /api/v1/guests`.
4. Com os cinco campos, a API cria o hóspede (com o consentimento `CHECKIN_FNRH`) e a FNRH `PENDING` na mesma transação. A resposta (**201**) traz `fnrh`, os dados lidos completos em `extracted` (para conferir com o documento), `reviewRequired` e `reviewReasons`. `reviewRequired: true` quer dizer que o OCR ficou em dúvida (campo inferido ou CPF inválido).
5. O recepcionista corrige o que estiver errado com `PUT /api/v1/guests/{id}` e confirma com `POST /api/v1/fnrh-registrations/{id}/confirm`, que muda o status para `CONFIRMED` e limpa o `reviewRequired`.

A criação e a confirmação entram na auditoria (recurso `FNRH`). A imagem fica só na memória durante a chamada: não é gravada nem registrada em log.

**Falhas do serviço de OCR**, sempre com `details: ["codigo: ..."]` e sem dado pessoal:

| Situação | Status | Código |
| --- | --- | --- |
| Foto sem texto legível, corrompida ou vazia | 422 | `TEXTO_NAO_ENCONTRADO`, `IMAGEM_ILEGIVEL`, `IMAGEM_VAZIA` |
| Imagem grande demais (`OCR_MAX_IMAGE_BYTES`, padrão 8 MB) | 413 | `IMAGEM_GRANDE_DEMAIS` |
| Corpo que não é imagem | 415 | `FORMATO_NAO_SUPORTADO` |
| Serviço fora do ar ou ocupado | 503 | `OCR_INDISPONIVEL`, `OCR_OCUPADO` |
| Serviço demorou mais que `OCR_TIMEOUT_SECONDS` (padrão 100) | 504 | `OCR_DEMOROU` |
| Chave errada ou resposta inesperada do serviço | 502 | `OCR_NAO_AUTORIZADO`, `OCR_ERRO`, `OCR_RESPOSTA_INVALIDA` |

Configuração (veja `.env.example`): `OCR_URL` (padrão `http://127.0.0.1:8001`), `OCR_API_KEY` (a mesma do serviço), `OCR_ENGINE` (`auto`, `tesseract` ou `easyocr`).

**Lentidão da leitura e da comparação.** O EasyOCR e o DeepFace rodam só na CPU (sem placa de vídeo compatível), então cada leitura de documento e cada comparação de rosto levam de alguns segundos a quase um minuto num notebook comum, mais ainda se ele estiver na bateria, no modo economia ou com muitos programas abertos. O que o projeto já faz: os dois serviços carregam o modelo ao ligar (a 1ª leitura do dia não paga o carregamento), pedidos esperam a vez numa fila em vez de serem recusados, o totem começa a ler o documento enquanto o hóspede tira as fotos do rosto e cada serviço registra no log, só com números, o tempo de cada etapa. Dois ajustes opcionais aceleram bastante e se desfazem com um clique: `scripts\ativar-ocr-rapido.bat` (`OCR_CANVAS_SIZE=1600`: no RG de teste a leitura caiu de 38 s para 20 s com os mesmos quatro campos; com 1280 o número do documento deixou de ser lido, por isso 1600) e `scripts\ativar-rosto-rapido.bat` (`FACIAL_DETECTOR=yunet` com o `retinaface` de reserva: a comparação do rosto cai de cerca de 43 s para menos de 1 s; rode antes `scripts\testar-pessoa-diferente.bat` com a foto de alguém que autorizou, o resultado não pode ser `compativel`); os desfazer são `scripts\desfazer-ocr-rapido.bat` e `scripts\desfazer-rosto-rapido.bat`, e depois de qualquer um é preciso rodar `parar.bat` e `iniciar.bat`. Memória também pesa: com o Java, o PostgreSQL, três servidores de desenvolvimento, o EasyOCR e o TensorFlow ligados, 8 GB de RAM ficam apertados e o Windows passa a usar o disco como memória, o que deixa tudo muito mais lento; feche navegador e programas que não são do teste. Para ver onde o tempo vai no seu computador, rode `scripts\medir-desempenho.bat` (leva alguns minutos; grava `medir-desempenho.txt`, sem dados pessoais; opções: `-Canvas -Frente f.jpg -Verso v.jpg` para testar a redução da detecção do OCR com um documento real, `-So rosto -Foto selfie.jpg` para medir só o rosto). Para ver o que o OCR realmente lê num documento e em que configuração ele acerta (campos certos e errados, linhas e pedaços de texto), use `scripts\diagnosticar-leitura.bat` (grava `medir-leitura.txt`, que traz dados do documento e fica fora do GitHub); com o `scripts\depurar-ocr.bat` ligado o serviço guarda a imagem exata que o totem enviou, para repetir a leitura depois. Veja também `ocr-servico/README.md` e `facial-servico/README.md`. Os tempos precisam caber uns nos outros: totem (150 s para o documento, 180 s para o rosto) ≥ API (`OCR_TIMEOUT_SECONDS`, `FACIAL_TIMEOUT_SECONDS`) ≥ fila do serviço + processamento.

**Tablet e celular.** A câmera do navegador só abre em HTTPS (ou em `localhost`), então o totem no tablet precisa de `iniciar-tablet.bat` no lugar de `iniciar.bat`: ele sobe o totem em HTTPS com certificado próprio e mostra no fim da janela a linha `Tablet: abra https://IP:5174`. Tablet e computador ficam na mesma rede Wi-Fi; o navegador avisa que a conexão não é privada (certificado próprio): toque em Avançado e Continuar; se o Windows perguntar pelo Firewall (Node.js), permita em redes Privadas. O IP mostrado é o da rede local (Wi-Fi ou cabo, faixas 192.168.x.x, 10.x.x.x e 172.16 a 172.31): adaptadores de VPN e redes virtuais (Radmin VPN, Hamachi, VirtualBox, VMware, WSL) são ignorados, porque o tablet não alcança o IP deles; se houver mais de um endereço válido, os outros aparecem na linha de baixo. Se o tablet ficar carregando sem abrir, confira com `ipconfig` o "Endereço IPv4" do adaptador Wi-Fi e use esse.

```powershell
# Terminal 1: serviço de OCR, com a mesma chave
cd ocr-servico
$env:OCR_API_KEY = "sua-chave"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8001

# Terminal 2: API (OCR_API_KEY igual à do serviço)
$env:OCR_API_KEY = "sua-chave"
mvn spring-boot:run

# Terminal 3: use SÓ documentos fictícios (veja ocr-prototipo/gerar_documentos_ficticios.py)
$uri = "http://localhost:8080/api/v1/fnrh-registrations/from-document?stayId=$stayId&consentAccepted=true"
$r = Invoke-RestMethod -Method Post -Uri $uri -Headers $headers -ContentType "image/png" -InFile "ocr-prototipo\amostras\cnh_nova_limpo.png"
$r.extracted; $r.reviewRequired
Invoke-RestMethod -Method Post -Uri "http://localhost:8080/api/v1/fnrh-registrations/$($r.fnrh.id)/confirm" -Headers $headers
```

Limitação: se o mesmo hóspede for lido duas vezes para a mesma estadia, são criados dois cadastros (a API não procura duplicados porque o CPF fica cifrado). Os testes automáticos simulam o serviço de OCR; o teste com o serviço de verdade é o passo manual acima.

## Comparação facial (M17)

A API chama o serviço facial (`facial-servico/`, que reaproveita o protótipo da M10) para comparar o rosto da **foto do documento** com o de uma **selfie**. O resultado é `COMPATIVEL`, `REVISAR` ou `DIFERENTE`. **O sistema nunca barra o hóspede sozinho**: só `COMPATIVEL` segue direto, e nos outros dois o recepcionista confere pessoalmente e segue. Rosto é dado biométrico (LGPD).

`POST /api/v1/fnrh-registrations/{id}/face-check` com JSON `{"documentImage": "<Base64>", "selfieImage": "<Base64>"}` (JPEG, PNG, WEBP ou BMP; JSON em vez de multipart para nada ir para o disco). Funciona para ADMIN, RECEPCIONISTA e TOTEM. O painel (M16) e o totem (M18) reenviam a foto do documento, porque a API não guarda imagens.

1. **Consentimento primeiro.** O hóspede precisa ter o consentimento `BIOMETRIA_FACIAL` ativo (`POST /api/v1/guests/{id}/consents`). Sem ele a resposta é **422** e o serviço facial nem é chamado. Revogar o consentimento impede novas comparações.
2. A API envia as duas imagens ao serviço (`FACIAL_URL`, `FACIAL_API_KEY`) e grava **só o resultado** e a data na FNRH (`facialResult`). Nenhuma imagem nem vetor facial é gravado, e nada vai para o log.
3. A resposta (**200**, sem cache) traz `result`, `ratio` (distância dividida pelo limiar do modelo; menor é mais parecido), `reason` (por exemplo, "rosto não detectado em selfie", caso em que não há `ratio`), `needsReview` e `confirmedManually`.
4. Para `REVISAR` ou `DIFERENTE`, o recepcionista confere o hóspede e segue com `POST /api/v1/fnrh-registrations/{id}/face-check/confirm`, que marca `facialConfirmedManually: true`. **409** se a comparação ainda não foi feita. Uma nova comparação cancela a confirmação manual anterior.

A comparação e a confirmação manual entram na auditoria (recurso `FNRH`). A confirmação facial é independente da confirmação da FNRH (`/confirm`, M15); como os dois se combinam no fluxo do hóspede é decisão da M18 (totem).

**Falhas do serviço facial**, sempre com `details: ["codigo: ..."]` e sem dado pessoal:

| Situação | Status | Código |
| --- | --- | --- |
| Imagem corrompida, vazia ou fora do Base64 | 422 | `IMAGEM_ILEGIVEL`, `IMAGEM_VAZIA`, `IMAGEM_INVALIDA` |
| Imagem grande demais (`FACIAL_MAX_IMAGE_BYTES`, padrão 8 MB cada) | 413 | `IMAGEM_GRANDE_DEMAIS` |
| Formato que não é imagem | 415 | `FORMATO_NAO_SUPORTADO` |
| Comparação ainda não feita (confirmação manual) | 409 | `VERIFICACAO_FACIAL_PENDENTE` |
| Serviço fora do ar, ou ocupado depois de esperar na fila do serviço | 503 | `FACIAL_INDISPONIVEL`, `FACIAL_OCUPADO` |
| Serviço demorou mais que `FACIAL_TIMEOUT_SECONDS` (padrão 170) | 504 | `FACIAL_DEMOROU` |
| Chave errada ou resposta inesperada do serviço | 502 | `FACIAL_NAO_AUTORIZADO`, `FACIAL_ERRO`, `FACIAL_RESPOSTA_INVALIDA` |

**Prova de vida simples (M19).** O corpo de `face-check` aceita um campo opcional `movementImage`: uma segunda selfie, com o rosto virado. O serviço confere se é a mesma pessoa e se houve movimento; se não for confirmado, um resultado `COMPATIVEL` volta como `REVISAR`, com o motivo em `reason` ("prova de vida: ..."). A prova de vida **nunca aprova nem reprova sozinha**: só pode mandar o caso para a recepção. Ela dificulta mostrar uma foto parada, mas não impede vídeo, máscara ou foto movida na frente da câmera. Sem o campo, o comportamento é o de antes.

Configuração (veja `.env.example`): `FACIAL_URL` (padrão `http://127.0.0.1:8002`), `FACIAL_API_KEY` (a mesma do serviço), `FACIAL_TIMEOUT_SECONDS`. O timeout é maior que o do OCR porque a comparação pode **esperar na fila** do serviço facial (ele compara um par por vez, até `FACIAL_ESPERA_SEGUNDOS`, padrão 100) e a primeira comparação carrega o modelo do DeepFace. O serviço **aquece o modelo ao ligar** (veja `facial-servico/README.md`). Mantenha `FACIAL_TIMEOUT_SECONDS` maior que a espera na fila somada à comparação: se a API desistir antes, o serviço continua ocupado e a próxima tentativa recebe "ocupado".

```powershell
# Terminal 1: serviço facial (Python 3.9 a 3.11), com a mesma chave
cd facial-servico
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:FACIAL_API_KEY = "sua-chave"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8002

# Terminal 2: API (FACIAL_API_KEY igual à do serviço)
$env:FACIAL_API_KEY = "sua-chave"
mvn spring-boot:run

# Terminal 3: use SÓ fotos suas ou de quem autorizou. $fnrhId é de uma FNRH cujo hóspede
# tem o consentimento BIOMETRIA_FACIAL.
$corpo = @{
  documentImage = [Convert]::ToBase64String([IO.File]::ReadAllBytes("facial-prototipo\amostras\documento.png"))
  selfieImage   = [Convert]::ToBase64String([IO.File]::ReadAllBytes("facial-prototipo\amostras\selfie.jpg"))
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://localhost:8080/api/v1/fnrh-registrations/$fnrhId/face-check" -Headers $headers -ContentType "application/json" -Body $corpo
```

Limitações: a **prova de vida** (impedir foto de foto) e o **ajuste dos limites** de decisão com mais pares são da M19; os limites atuais (85% e 115% do limiar do modelo) são um ponto de partida, e a amostra da M10 foi pequena. Os testes automáticos da API Java simulam o serviço facial; o teste com o DeepFace de verdade é o passo manual acima.

## Envio ao PMS (M20)

Depois que o recepcionista confirma a FNRH (`POST /api/v1/fnrh-registrations/{id}/confirm`), ela pode ser enviada ao sistema do hotel (PMS) com `POST /api/v1/fnrh-registrations/{id}/send-to-pms` (perfis ADMIN e RECEPCIONISTA; o TOTEM recebe 403). Como não há PMS real, o projeto traz um **PMS simulado** em `pms-simulado/` (Python, só biblioteca padrão, roda sem internet).

- **Idempotência.** O envio leva o cabeçalho `Idempotency-Key: fnrh-<id da FNRH>`, fixo por FNRH. O PMS devolve o mesmo recibo se receber de novo, e a API não chama o PMS para uma FNRH já enviada (responde 200 com `pmsStatus: SENT`). Resultado: a FNRH chega **uma única vez**, mesmo com o envio repetido.
- **Falhas.** Rede, timeout, 429 e 5xx são repetidos até `PMS_MAX_ATTEMPTS` vezes (padrão 3, com espera de `PMS_RETRY_DELAY_MILLIS` x nº da tentativa). Recusas (chave inválida, dados recusados) não são repetidas. Se todas falharem, a FNRH continua `CONFIRMED` e fica com `pmsStatus: SEND_ERROR` ("erro de envio"); a resposta é 503 (indisponível), 504 (demorou) ou 502 (recusa), com `details: ["codigo: ..."]` e sem dado pessoal. Basta chamar o endpoint de novo para reenviar. `409 FNRH_NAO_CONFIRMADA` se a FNRH não foi confirmada.
- **Situação na FNRH:** `pmsStatus` (`NOT_SENT`, `SENT`, `SEND_ERROR`), `pmsAttempts` (soma dos reenvios) e `pmsSentAt`. Migração V9. Nenhum dado pessoal é gravado nessa etapa.
- **Privacidade.** O que vai ao PMS (nome, CPF, nascimento, documento, estadia) só existe na memória durante o envio. A leitura dos dados do hóspede é auditada, e o envio e o erro entram na auditoria (recurso `FNRH`).

Configuração (veja `.env.example`): `PMS_URL` (padrão `http://127.0.0.1:8003`), `PMS_API_KEY` (a mesma do PMS), `PMS_TIMEOUT_SECONDS`, `PMS_MAX_ATTEMPTS`, `PMS_RETRY_DELAY_MILLIS`.

```powershell
# Janela do PMS simulado (precisa só de Python; não há o que instalar)
cd pms-simulado
$env:PMS_API_KEY = "<a mesma PMS_API_KEY do .env>"
python app.py                                   # porta 8003
# Para demonstrar as tentativas: os 2 primeiros envios falham
$env:PMS_FALHAS_INICIAIS = "2"; python app.py

# Enviar uma FNRH confirmada (rode duas vezes: o PMS registra uma só)
Invoke-RestMethod -Method Post -Uri "http://localhost:8080/api/v1/fnrh-registrations/$fnrhId/send-to-pms" -Headers $headers
# O que o PMS recebeu (sem dados pessoais) e zerar entre ensaios
Invoke-RestMethod -Uri http://127.0.0.1:8003/api/v1/fnrh -Headers @{ "X-Api-Key" = $env:PMS_API_KEY }
Invoke-RestMethod -Method Delete -Uri http://127.0.0.1:8003/api/v1/fnrh -Headers @{ "X-Api-Key" = $env:PMS_API_KEY }
```

Limitações: o PMS simulado guarda tudo em memória (reiniciar zera) e não imita nenhum PMS comercial; o contrato (`fnrh_id`, `estadia_id`, `hotel_id`, `entrada`, `saida`, `hospede{...}`) é nosso e teria de ser adaptado a um PMS real. O envio é acionado pelo endpoint; o painel e o totem ainda não têm botão para ele.
