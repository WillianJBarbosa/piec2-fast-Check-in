"""Lê uma imagem de documento e devolve as linhas de texto.

Motores: EasyOCR (instala só com pip) e Tesseract (precisa do programa
instalado, com o idioma português). O modo "auto" usa o EasyOCR se ele estiver
instalado e, senão, o Tesseract.
"""
import os
import threading
import time

import cv2
import numpy as np


def carregar_imagem(caminho):
    """Abre a imagem mesmo se o caminho tiver acento (comum no Windows)."""
    dados = np.fromfile(caminho, dtype=np.uint8)
    img = cv2.imdecode(dados, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Não consegui abrir a imagem: {caminho}")
    return img


def decodificar(dados):
    """Abre uma imagem que já está na memória (bytes), sem passar pelo disco."""
    if not dados:
        raise ValueError("A imagem está vazia.")
    img = cv2.imdecode(np.frombuffer(dados, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Não consegui abrir a imagem: o arquivo está corrompido ou não é uma imagem aceita.")
    return img


def _angulo_do_texto(cinza, limite=10.0, passo=0.5):
    """Estima a inclinação do texto, em graus, entre -limite e +limite.

    Gira uma versão pequena e binária da imagem e escolhe o ângulo em que as
    linhas de texto ficam mais "alinhadas" (maior variação entre linhas com
    muita tinta e linhas vazias). Devolve 0 quando o ganho é pequeno, para não
    mexer em imagens que já estão retas.
    """
    altura, largura = cinza.shape[:2]
    fator = 600.0 / largura
    pequena = cv2.resize(cinza, (600, max(1, int(altura * fator))), interpolation=cv2.INTER_AREA)
    _, binaria = cv2.threshold(pequena, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    h, w = binaria.shape
    centro = (w / 2, h / 2)

    def pontuacao(angulo):
        matriz = cv2.getRotationMatrix2D(centro, angulo, 1.0)
        girada = cv2.warpAffine(binaria, matriz, (w, h), flags=cv2.INTER_NEAREST)
        return float(np.var(girada.sum(axis=1, dtype=np.float64)))

    base = pontuacao(0.0)
    melhor_angulo, melhor = 0.0, base
    for angulo in np.arange(-limite, limite + passo, passo):
        nota = pontuacao(float(angulo))
        if nota > melhor:
            melhor_angulo, melhor = float(angulo), nota
    if abs(melhor_angulo) < 1.0 or melhor < base * 1.05:
        return 0.0
    return melhor_angulo


def endireitar(img):
    """Corrige pequenas inclinações (até 10 graus) comuns em fotos tiradas à mão."""
    cinza = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    angulo = _angulo_do_texto(cinza)
    if angulo == 0.0:
        return img
    altura, largura = img.shape[:2]
    matriz = cv2.getRotationMatrix2D((largura / 2, altura / 2), angulo, 1.0)
    return cv2.warpAffine(img, matriz, (largura, altura), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def preparar(img, largura_alvo=1800, largura_max=3200):
    """Ajusta o tamanho, endireita, passa para cinza e melhora o contraste.

    Fotos de celular grandes demais são reduzidas (menos memória e tempo); as
    pequenas são ampliadas. Ajuda em fotos de celular.
    """
    altura, largura = img.shape[:2]
    if largura > largura_max:
        fator = largura_max / largura
        img = cv2.resize(img, (largura_max, max(1, int(altura * fator))), interpolation=cv2.INTER_AREA)
    elif largura < largura_alvo:
        fator = largura_alvo / largura
        img = cv2.resize(img, (int(largura * fator), int(altura * fator)), interpolation=cv2.INTER_CUBIC)
    img = endireitar(img)
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cinza = cv2.fastNlMeansDenoising(cinza, None, 10, 7, 21)
    return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(cinza)


def _pytesseract():
    """Importa o pytesseract já apontando para TESSERACT_CMD, se estiver definida."""
    import pytesseract

    comando = os.environ.get("TESSERACT_CMD")
    if comando:
        pytesseract.pytesseract.tesseract_cmd = comando
    return pytesseract


def _linhas_tesseract(img):
    pytesseract = _pytesseract()
    idioma = os.environ.get("OCR_LANG", "por")
    texto = pytesseract.image_to_string(img, lang=idioma, config="--psm 6")
    return [l.strip() for l in texto.splitlines() if l.strip()]


_leitor_easyocr = None
_trava_do_leitor = threading.Lock()


def _leitor():
    """O leitor do EasyOCR é pesado de carregar (dezenas de segundos): carrega uma vez só, mesmo que duas leituras
    (ou o aquecimento e uma leitura) peçam ao mesmo tempo; quem chega depois espera o carregamento terminar."""
    global _leitor_easyocr
    if _leitor_easyocr is None:
        with _trava_do_leitor:
            if _leitor_easyocr is None:
                import easyocr

                _leitor_easyocr = easyocr.Reader(["pt"], gpu=False, verbose=False)
    return _leitor_easyocr


def _opcoes_do_easyocr():
    """OCR_CANVAS_SIZE (px, de 640 em diante): tamanho máximo da imagem na DETECÇÃO de texto, que é a parte lenta da
    leitura (mais de 80% do tempo numa CPU comum). Imagem maior que isso é reduzida só para detectar; vazio ou inválido
    mantém o padrão do EasyOCR (2560). Valide com `medir_tempo.py --canvas` antes de usar em documentos de verdade."""
    try:
        tamanho = int(os.environ.get("OCR_CANVAS_SIZE", "").strip())
    except ValueError:
        return {}
    return {"canvas_size": tamanho} if tamanho >= 640 else {}


def _rotulo_pequeno_no_comeco(linha):
    """O rótulo pequeno (NOME) que o RG imprime na mesma linha do valor, bem menor que ele? O EasyOCR lê esse rótulo
    sozinho, num recorte minúsculo, e devolve lixo (MOMG, UNV). Colado no começo do nome ele o estraga; separado numa
    linha de cima, como nos documentos que trazem o rótulo acima do valor, o nome fica limpo.

    Só conta quando o primeiro pedaço é curto (até 6 caracteres), tem menos de 80% da altura do pedaço seguinte, e o
    pedaço seguinte parece um nome (três palavras ou mais, só letras). Rótulo do mesmo tamanho do valor, rótulo
    comprido (NATURALIDADE) e valor curto (CPF 143.923.074-92) ficam como estão."""
    if len(linha) < 2:
        return False
    primeiro, segundo = linha[0], linha[1]
    texto = segundo["texto"].strip()
    palavras = texto.split()
    return (0 < len(primeiro["texto"].strip()) <= 6 and primeiro["alt"] <= 0.8 * segundo["alt"]
            and len(palavras) >= 3 and all(c.isalpha() or c.isspace() or c in "'-." for c in texto))


_SOBREPOSICAO_MINIMA = 0.5  # fração da faixa mais estreita que precisa estar na mesma altura


def _montar_linhas(caixas):
    """Junta os pedaços de texto que o EasyOCR devolveu (cada um com texto, x, y do centro e altura) em linhas,
    de cima para baixo e da esquerda para a direita.

    Um pedaço entra na linha de cima quando sua faixa vertical (y ± altura/2) cobre pelo menos metade da faixa mais
    estreita entre ele e a linha, medida pela mediana dos pedaços que a linha já tem. Assim um rótulo pequeno na
    altura de um valor grande fica junto dele, mas um pedaço alto e solto (a borda do plástico lida como "1") não
    cola duas linhas vizinhas, como acontecia quando só a distância entre os centros contava: no RG do Eduardo isso
    juntava o rótulo DATA DE NASCIMENTO, a data e a linha do documento de origem numa só e o nascimento se perdia."""
    caixas = sorted(caixas, key=lambda c: c["y"])
    linhas = []
    for c in caixas:
        if linhas:
            atual = linhas[-1]
            ys, hs = sorted(b["y"] for b in atual), sorted(b["alt"] for b in atual)
            y_ref, alt_ref = ys[len(ys) // 2], hs[len(hs) // 2]
            sobra = min(c["y"] + c["alt"] / 2, y_ref + alt_ref / 2) - max(c["y"] - c["alt"] / 2, y_ref - alt_ref / 2)
            if sobra >= _SOBREPOSICAO_MINIMA * min(c["alt"], alt_ref):
                atual.append(c)
                continue
        linhas.append([c])
    saida = []
    for linha in linhas:
        linha = sorted(linha, key=lambda c: c["x"])
        if _rotulo_pequeno_no_comeco(linha):
            saida.append(linha[0]["texto"])
            linha = linha[1:]
        saida.append(" ".join(c["texto"] for c in linha))
    return saida


def _caixas_easyocr(img, **opcoes):
    """Pedaços de texto que o EasyOCR achou, cada um com texto, x (borda esquerda), y (centro), altura e confiança.
    `opcoes` vão direto para o readtext do EasyOCR e valem mais que o OCR_CANVAS_SIZE (medir_tempo.py usa isso)."""
    achados = _leitor().readtext(img, **{**_opcoes_do_easyocr(), **opcoes})
    caixas = []
    for pontos, texto, confianca in achados:
        ys = [p[1] for p in pontos]
        xs = [p[0] for p in pontos]
        caixas.append({"texto": texto, "x": min(xs), "y": (min(ys) + max(ys)) / 2, "alt": max(ys) - min(ys),
                       "conf": confianca})
    return caixas


def _linhas_easyocr(img, **opcoes):
    """`opcoes` vão direto para o readtext do EasyOCR e valem mais que o OCR_CANVAS_SIZE (medir_tempo.py usa isso)."""
    return _montar_linhas(_caixas_easyocr(img, **opcoes))


def disponivel(motor):
    try:
        if motor == "easyocr":
            import easyocr  # noqa: F401
        else:
            _pytesseract().get_tesseract_version()
        return True
    except Exception:
        return False


def escolher_motor(motor="auto"):
    if motor != "auto":
        return motor
    return "easyocr" if disponivel("easyocr") else "tesseract"


def aquecer(motor="auto"):
    """Carrega o motor e faz uma leitura de mentira (uma frase escrita numa imagem), para a primeira leitura de
    verdade não pagar o carregamento do modelo. Devolve o motor aquecido."""
    motor = escolher_motor(motor)
    if motor == "easyocr":
        img = np.full((160, 700), 255, dtype=np.uint8)
        cv2.putText(img, "FAST CHECK IN 123", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 2.0, 0, 4, cv2.LINE_AA)
        _linhas_easyocr(img)
    return motor


def ler_linhas_de_imagem(img, motor="auto", tempos=None):
    """Devolve (linhas, motor_usado) a partir de uma imagem já aberta (BGR).

    Se `tempos` for um dict, recebe o tempo (ms) do preparo da imagem e da leitura, para achar o gargalo."""
    motor = escolher_motor(motor)
    t0 = time.monotonic()
    img = preparar(img)
    t1 = time.monotonic()
    linhas = _linhas_easyocr(img) if motor == "easyocr" else _linhas_tesseract(img)
    if tempos is not None:
        tempos["preparo_ms"] = int((t1 - t0) * 1000)
        tempos["leitura_ms"] = int((time.monotonic() - t1) * 1000)
    return linhas, motor


def ler_linhas(caminho, motor="auto"):
    """Devolve (linhas, motor_usado)."""
    return ler_linhas_de_imagem(carregar_imagem(caminho), motor)
