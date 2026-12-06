# Scripts

Atalhos para Windows. Quem quer só ligar o sistema usa os três da raiz do projeto (`iniciar.bat`, `iniciar-tablet.bat` e `parar.bat`); estes aqui são os de uso eventual. Todos funcionam com dois cliques e trabalham na pasta do projeto (a que tem o `pom.xml`), então o `.env`, as pastas `amostras` e os arquivos de resultado ficam onde sempre ficaram.

| Script | Para que serve |
| --- | --- |
| `iniciar-tudo.ps1`, `parar-tudo.ps1` | O que está por trás do `iniciar.bat` e do `parar.bat` (não precisa abrir) |
| `iniciar-painel.bat` | Sobe só a API e o painel, sem OCR, facial e PMS simulado. Bom para testar o login e as telas |
| `iniciar-celular.bat` | Como o `iniciar.bat`, com o totem acessível pela rede, mas em HTTP (a câmera não abre). Para câmera no tablet ou no celular use o `iniciar-tablet.bat` da raiz |
| `criar-usuario.bat`, `criar-usuario.ps1`, `criar-usuario.sql` | Cria ou redefine um usuário do painel direto no PostgreSQL (primeiro acesso, senha esquecida). O `.sql` é a alternativa para colar no pgAdmin |
| `ativar-ocr-rapido.bat`, `desfazer-ocr-rapido.bat` | Liga e desfaz a leitura rápida do documento (`OCR_CANVAS_SIZE=1600` no `.env`) |
| `ativar-rosto-rapido.bat`, `desfazer-rosto-rapido.bat` | Liga e desfaz a comparação rápida do rosto (`FACIAL_DETECTOR=yunet` com o `retinaface` de reserva) |
| `testar-pessoa-diferente.bat` | Compara a sua selfie com a foto de outra pessoa (que autorizou). Rode antes de ligar o rosto rápido: o resultado não pode ser `compativel` |
| `medir-desempenho.bat`, `medir-desempenho.ps1` | Mede o tempo da leitura do documento e da comparação do rosto neste computador (resultado em `medir-desempenho.txt`) |
| `medir-ocr-real.bat`, `medir-rosto.bat` | Atalhos do anterior, com os documentos e as fotos de teste da pasta `amostras` |
| `depurar-ocr.bat` | Liga e desliga a depuração: o serviço passa a guardar a imagem que o totem enviou e o que o OCR leu |
| `diagnosticar-leitura.bat` | Mostra o que o OCR enxerga num documento, em várias configurações, e confere com o gabarito |

Depois de ligar ou desfazer o OCR rápido ou o rosto rápido, rode `parar.bat` e `iniciar.bat` para carregar a mudança.

Os resultados (`medir-*.txt`) podem trazer dados do documento e ficam fora do GitHub (estão no `.gitignore`). Não os publique.
