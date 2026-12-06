"""Núcleo do serviço: recebe os bytes de uma imagem e devolve os campos do documento.

Não depende do FastAPI, então pode ser testado sozinho. A imagem existe só na
memória: nada é gravado em disco e nada do que foi lido vai para o log.
"""
import io
import logging
import os
import sys
import threading
import time
from functools import lru_cache
from pathlib import Path

from PIL import Image

# O OCR e o extrator vivem em ocr-prototipo (uma única cópia do código).
_NUCLEO = Path(os.environ.get("OCR_NUCLEO_DIR") or Path(__file__).resolve().parent.parent / "ocr-prototipo")
if str(_NUCLEO) not in sys.path:
    sys.path.insert(0, str(_NUCLEO))

import extrator  # noqa: E402
import ocr_motor  # noqa: E402

log = logging.getLogger("ocr")

MOTORES = ("auto", "easyocr", "tesseract")
MAX_PIXELS = int(os.environ.get("OCR_MAX_PIXELS", 40_000_000))
MIN_LETRAS = 15  # abaixo disso o OCR praticamente não leu texto


class ErroDeLeitura(Exception):
    """Erro que o serviço devolve ao cliente com um código estável e uma mensagem clara."""

    def __init__(self, status, codigo, mensagem):
        super().__init__(mensagem)
        self.status = status
        self.codigo = codigo
        self.mensagem = mensagem


def formato_da_imagem(dados):
    """Reconhece o formato pelos primeiros bytes (não confia no Content-Type)."""
    if dados.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if dados.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if dados.startswith(b"BM"):
        return "bmp"
    if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "webp"
    return None


@lru_cache(maxsize=1)
def motor_padrao():
    return ocr_motor.escolher_motor("auto")


def _conferir_tamanho_em_pixels(dados):
    """Lê só o cabeçalho para recusar imagens gigantes antes de decodificá-las."""
    try:
        with Image.open(io.BytesIO(dados)) as imagem:
            largura, altura = imagem.size
    except Exception:
        raise ErroDeLeitura(
            422, "IMAGEM_ILEGIVEL",
            "Não consegui abrir a imagem: o arquivo está corrompido ou incompleto. Envie a foto de novo.",
        )
    if largura * altura > MAX_PIXELS:
        raise ErroDeLeitura(
            413, "IMAGEM_GRANDE_DEMAIS",
            f"A imagem tem {largura}x{altura} pixels, mais do que o aceito. Reduza a resolução da foto.",
        )


_AMOSTRAS = _NUCLEO / "amostras"  # pasta que o .gitignore já ignora


def _guardar_linhas_para_depuracao(linhas):
    """Só quando a pessoa pede: se existir ocr-prototipo/amostras/DEPURAR.txt, grava as linhas que o OCR leu em
    ocr-prototipo/amostras/ultima-leitura.txt (sobrescreve a cada leitura). Serve para ver o que o OCR realmente
    enxergou quando um campo não é lido. Contém dados pessoais: por isso é opt-in, fica numa pasta fora do git e
    nada disso vai para o log. Para desligar, apague o DEPURAR.txt e o ultima-leitura.txt."""
    try:
        if (_AMOSTRAS / "DEPURAR.txt").exists():
            (_AMOSTRAS / "ultima-leitura.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    except OSError:
        pass  # depuração nunca derruba a leitura


_MANTER_CAPTURAS = 12


def _nome_da_captura():
    return time.strftime("%Y-%m-%d_%H%M%S") + f"_{int(time.time() * 1000) % 1000:03d}"


def _guardar_captura_para_depuracao(dados, linhas, resultado, tempos):
    """Junto com o DEPURAR.txt: guarda a imagem exata que chegou (no totem, frente e verso empilhados), os campos que o
    extrator tirou e as linhas que o OCR leu em ocr-prototipo/amostras/capturas/ (as 12 últimas). Com isso dá para repetir
    a mesma leitura depois, em outras configurações ou com o extrator corrigido (scripts/diagnosticar-leitura.bat --imagem ...).
    Contém dados pessoais: é opt-in, fica numa pasta fora do git e nada disso vai para o log."""
    try:
        if not (_AMOSTRAS / "DEPURAR.txt").exists():
            return
        pasta = _AMOSTRAS / "capturas"
        pasta.mkdir(exist_ok=True)
        formato = formato_da_imagem(dados) or "bin"
        nome = _nome_da_captura()
        (pasta / f"{nome}.{'jpg' if formato == 'jpeg' else formato}").write_bytes(dados)
        texto = [f"captura {nome} | {len(dados) // 1024} KB | OCR_CANVAS_SIZE={os.environ.get('OCR_CANVAS_SIZE') or 'padrao'}"
                 f" | preparo {tempos.get('preparo_ms', '-')} ms, leitura {tempos.get('leitura_ms', '-')} ms", "campos:"]
        for campo in ("nome", "cpf", "data_nascimento", "numero_documento"):
            info = (resultado.get("campos") or {}).get(campo) or {}
            texto.append(f"  {campo:16s}: {info.get('valor')!s:34s} ({info.get('origem')})")
        texto.append(f"linhas ({len(linhas)}):")
        texto += [f"  {n:03d}| {linha}" for n, linha in enumerate(linhas, 1)]
        (pasta / f"{nome}.txt").write_text("\n".join(texto) + "\n", encoding="utf-8")
        for antiga in sorted(pasta.glob("*.txt"))[:-_MANTER_CAPTURAS]:  # só as últimas
            for arquivo in pasta.glob(antiga.stem + ".*"):
                arquivo.unlink()
    except OSError:
        pass  # depuração nunca derruba a leitura


def processar(dados, motor="auto"):
    """Devolve o resultado da leitura ou levanta ErroDeLeitura."""
    if motor not in MOTORES:
        raise ErroDeLeitura(400, "MOTOR_INVALIDO", f"Motor desconhecido. Use um de: {', '.join(MOTORES)}.")
    if not dados:
        raise ErroDeLeitura(422, "IMAGEM_VAZIA", "A requisição não trouxe nenhuma imagem.")
    if formato_da_imagem(dados) is None:
        raise ErroDeLeitura(415, "FORMATO_NAO_SUPORTADO", "Formato não suportado. Envie JPEG, PNG, WEBP ou BMP.")

    _conferir_tamanho_em_pixels(dados)
    try:
        imagem = ocr_motor.decodificar(dados)
    except ValueError:
        raise ErroDeLeitura(
            422, "IMAGEM_ILEGIVEL",
            "Não consegui abrir a imagem: o arquivo está corrompido ou incompleto. Envie a foto de novo.",
        )

    escolhido = ocr_motor.escolher_motor(motor)
    if not ocr_motor.disponivel(escolhido):
        raise ErroDeLeitura(503, "MOTOR_INDISPONIVEL", f"O motor de OCR '{escolhido}' não está instalado no servidor.")

    tempos = {}
    try:
        linhas, usado = ocr_motor.ler_linhas_de_imagem(imagem, escolhido, tempos)
    except Exception as erro:
        # Não repassa a mensagem original: ela pode trazer pedaços do conteúdo.
        raise ErroDeLeitura(500, "FALHA_NO_OCR", "O OCR falhou ao processar a imagem.") from None

    if sum(c.isalpha() for linha in linhas for c in linha) < MIN_LETRAS:
        raise ErroDeLeitura(
            422, "TEXTO_NAO_ENCONTRADO",
            "Não encontrei texto legível. Fotografe o documento inteiro, reto, com boa luz e sem reflexo.",
        )

    _guardar_linhas_para_depuracao(linhas)
    t0 = time.monotonic()
    resultado = extrator.extrair(linhas)
    # Só números: o tempo de cada etapa mostra onde está a demora (preparo da imagem, leitura, extração).
    _guardar_captura_para_depuracao(dados, linhas, resultado, tempos)
    log.info("ocr etapas preparo_ms=%s leitura_ms=%s extracao_ms=%d largura=%d altura=%d",
             tempos.get("preparo_ms", "-"), tempos.get("leitura_ms", "-"), (time.monotonic() - t0) * 1000,
             imagem.shape[1], imagem.shape[0])
    return {**resultado, "motor": usado, "corpo_guest": extrator.para_api(resultado)}


def executar_com_fila(vagas, espera, funcao, *args):
    """Roda `funcao(*args)` quando houver vaga, esperando na fila até `espera` segundos.

    Recusar na hora fazia a leitura falhar quando a anterior ainda não tinha terminado (por exemplo, a primeira do dia,
    que carrega o modelo, ou um teste repetido logo em seguida). Só depois de `espera` segundos sem vaga vem o 429.
    Pegar e devolver a vaga acontece na mesma chamada, então ninguém deixa a vaga presa."""
    chegou = time.monotonic()
    if not vagas.acquire(timeout=max(float(espera), 0.0)):
        raise ErroDeLeitura(429, "SERVICO_OCUPADO", "O serviço está processando outros documentos. Tente em instantes.")
    esperou = time.monotonic() - chegou
    if esperou >= 1:
        log.info("ocr esperou a vez ms=%d", esperou * 1000)
    try:
        return funcao(*args)
    finally:
        vagas.release()


# ---- aquecimento -------------------------------------------------------------------------------------------------
# A primeira leitura depois de ligar o serviço é a lenta: o PyTorch carrega, os modelos do EasyOCR são lidos e a rede
# é montada. Aquecer ao ligar tira esse custo da frente do hóspede.
_estado_do_aquecimento = "nao_iniciado"  # nao_iniciado | em_andamento | pronto | falhou


def estado_do_aquecimento():
    return _estado_do_aquecimento


def aquecer(motor="auto", carregador=None):
    """Aquece o motor de OCR. Nunca levanta erro: se falhar, a primeira leitura carrega o que faltar."""
    global _estado_do_aquecimento
    _estado_do_aquecimento = "em_andamento"
    inicio = time.monotonic()
    try:
        usado = (carregador or ocr_motor.aquecer)(motor)
        _estado_do_aquecimento = "pronto"
        log.info("ocr aquecido motor=%s s=%.1f", usado, time.monotonic() - inicio)
    except Exception as erro:  # só o tipo vai para o log
        _estado_do_aquecimento = "falhou"
        log.warning("ocr aquecimento falhou tipo=%s (a primeira leitura vai carregar o motor)", type(erro).__name__)


def aquecer_em_segundo_plano(**opcoes):
    """Começa o aquecimento numa thread e devolve na hora (o serviço já pode receber pedidos, que esperam o motor)."""
    global _estado_do_aquecimento
    _estado_do_aquecimento = "em_andamento"
    fio = threading.Thread(target=aquecer, kwargs=opcoes, daemon=True, name="aquecimento-ocr")
    fio.start()
    return fio
