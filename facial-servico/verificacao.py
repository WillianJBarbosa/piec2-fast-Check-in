"""Núcleo do serviço facial (M17): recebe duas imagens e devolve compativel, revisar ou diferente.

Não depende do FastAPI, então pode ser testado sozinho. As imagens existem só na
memória: nada é gravado em disco e nada do que foi comparado vai para o log.
O sistema nunca reprova sozinho: sem rosto ou na faixa do meio, o resultado é
"revisar" e o recepcionista confere.
"""
import base64
import binascii
import io
import logging
import os
import sys
import threading
import time
from pathlib import Path

from PIL import Image

# A comparação e a decisão vivem em facial-prototipo (uma única cópia do código).
_NUCLEO = Path(os.environ.get("FACIAL_NUCLEO_DIR") or Path(__file__).resolve().parent.parent / "facial-prototipo")
if str(_NUCLEO) not in sys.path:
    sys.path.insert(0, str(_NUCLEO))

import comparar_rosto  # noqa: E402
import vivacidade  # noqa: E402

log = logging.getLogger("facial")

MODELO = os.environ.get("FACIAL_MODELO", "ArcFace")
DETECTOR = os.environ.get("FACIAL_DETECTOR", "retinaface")
MAX_PIXELS = int(os.environ.get("FACIAL_MAX_PIXELS", 40_000_000))


class ErroDeVerificacao(Exception):
    """Erro devolvido ao cliente com um código estável e uma mensagem clara, sem dado pessoal."""

    def __init__(self, status, codigo, mensagem):
        super().__init__(mensagem)
        self.status = status
        self.codigo = codigo
        self.mensagem = mensagem


def formato_da_imagem(dados):
    """Reconhece o formato pelos primeiros bytes (não confia no que o cliente declarou)."""
    if dados.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if dados.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if dados.startswith(b"BM"):
        return "bmp"
    if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "webp"
    return None


def decodificar_imagem(campo, valor, max_bytes):
    """Converte o Base64 de um campo em bytes e confere tamanho, formato e dimensões."""
    if not isinstance(valor, str) or not valor.strip():
        raise ErroDeVerificacao(422, "IMAGEM_VAZIA", f"A imagem '{campo}' não foi enviada.")
    # Recusa antes de decodificar: o Base64 tem cerca de 4/3 do tamanho original.
    if len(valor) > (max_bytes * 4) // 3 + 8:
        raise ErroDeVerificacao(413, "IMAGEM_GRANDE_DEMAIS",
                                f"A imagem '{campo}' passa de {max_bytes // (1024 * 1024)} MB.")
    try:
        dados = base64.b64decode(valor, validate=True)
    except (binascii.Error, ValueError):
        raise ErroDeVerificacao(422, "IMAGEM_INVALIDA", f"A imagem '{campo}' não está em Base64 válido.") from None
    if not dados:
        raise ErroDeVerificacao(422, "IMAGEM_VAZIA", f"A imagem '{campo}' está vazia.")
    if len(dados) > max_bytes:
        raise ErroDeVerificacao(413, "IMAGEM_GRANDE_DEMAIS",
                                f"A imagem '{campo}' passa de {max_bytes // (1024 * 1024)} MB.")
    if formato_da_imagem(dados) is None:
        raise ErroDeVerificacao(415, "FORMATO_NAO_SUPORTADO",
                                f"A imagem '{campo}' tem formato não suportado. Envie JPEG, PNG, WEBP ou BMP.")
    try:
        with Image.open(io.BytesIO(dados)) as imagem:
            largura, altura = imagem.size
    except Exception:
        raise ErroDeVerificacao(422, "IMAGEM_ILEGIVEL",
                                f"Não consegui abrir a imagem '{campo}': o arquivo está corrompido ou incompleto.") from None
    if largura * altura > MAX_PIXELS:
        raise ErroDeVerificacao(413, "IMAGEM_GRANDE_DEMAIS",
                                f"A imagem '{campo}' tem {largura}x{altura} pixels, mais do que o aceito.")
    return dados


def verificar(corpo, max_bytes, modelo=None, detector=None, comparador=None, avaliador_vida=None):
    """Compara o rosto do documento com o da selfie. `corpo` é o JSON já lido: {"documento", "selfie"}.

    Campo opcional "movimento": segunda selfie, com o rosto virado (prova de vida simples, M19). Sem ele
    nada muda. Com ele, se o movimento não for confirmado, um resultado "compativel" vira "revisar"; a prova
    de vida nunca aprova nem reprova ninguém sozinha.
    """
    if not isinstance(corpo, dict):
        raise ErroDeVerificacao(422, "CORPO_INVALIDO", "Envie um JSON com os campos 'documento' e 'selfie' em Base64.")
    documento = decodificar_imagem("documento", corpo.get("documento"), max_bytes)
    selfie = decodificar_imagem("selfie", corpo.get("selfie"), max_bytes)
    movimento = None
    if corpo.get("movimento") not in (None, ""):
        movimento = decodificar_imagem("movimento", corpo.get("movimento"), max_bytes)

    # A mesma foto é detectada uma vez só, mesmo usada na comparação e na prova de vida (a detecção é a parte lenta).
    with comparar_rosto.cache_de_deteccoes():
        comparador = comparador or comparar_rosto.comparar
        t0 = time.monotonic()
        try:
            r = comparador(documento, selfie, modelo=modelo or MODELO, detector=detector or DETECTOR)
        except ValueError:
            raise ErroDeVerificacao(422, "IMAGEM_ILEGIVEL",
                                    "Não consegui abrir uma das imagens. Tire a foto de novo.") from None
        resposta = {
            "resultado": r["resultado"],
            "precisa_revisao": r["resultado"] != "compativel",
            "modelo": r["modelo"],
        }
        if "razao" in r:
            resposta["razao"] = r["razao"]
        if "motivo" in r:
            resposta["motivo"] = r["motivo"]

        t1 = time.monotonic()
        vida_ms = "-"
        if movimento is not None:
            avaliador_vida = avaliador_vida or vivacidade.avaliar
            try:
                # A mesma pessoa nas duas selfies é conferida com o mesmo modelo e detector da comparação principal.
                vida = avaliador_vida(
                    selfie, movimento, detector or DETECTOR,
                    lambda a, b: comparador(a, b, modelo=modelo or MODELO, detector=detector or DETECTOR),
                )
            except ValueError:
                raise ErroDeVerificacao(422, "IMAGEM_ILEGIVEL",
                                        "Não consegui abrir uma das imagens. Tire a foto de novo.") from None
            vida_ms = int((time.monotonic() - t1) * 1000)
            resposta["vivacidade"] = "confirmada" if vida["confirmada"] else "nao_confirmada"
            if not vida["confirmada"]:
                resposta["precisa_revisao"] = True
                if resposta["resultado"] == "compativel":
                    resposta["resultado"] = "revisar"
                motivos = [m for m in (resposta.get("motivo"), vida["motivo"]) if m]
                resposta["motivo"] = "; ".join(motivos)
        # Só números: onde o tempo foi (comparação com o documento x prova de vida) e o tamanho das fotos.
        log.info("facial etapas comparacao_ms=%d vida_ms=%s detector=%s modelo=%s selfie_bytes=%d",
                 (t1 - t0) * 1000, vida_ms, detector or DETECTOR, modelo or MODELO, len(selfie))
        return resposta


def executar_com_fila(vagas, espera, funcao, *args):
    """Roda `funcao(*args)` quando houver vaga, esperando na fila até `espera` segundos.

    O DeepFace é pesado e compara um par de fotos por vez. Quem chega com a vaga ocupada (a comparação anterior ainda
    não terminou, ou o modelo está carregando) espera a sua vez em vez de ser recusado na hora: recusar fazia o
    check-in perder o resultado do rosto. Só depois de `espera` segundos sem vaga vem o 429. Pegar e devolver a vaga
    acontece na mesma chamada, então ninguém deixa a vaga presa, nem quando o cliente desiste da espera.
    """
    chegou = time.monotonic()
    if not vagas.acquire(timeout=max(float(espera), 0.0)):
        raise ErroDeVerificacao(429, "SERVICO_OCUPADO",
                                "O serviço está comparando outras fotos. Tente em instantes.")
    esperou = time.monotonic() - chegou
    if esperou >= 1:
        log.info("facial esperou a vez ms=%d", esperou * 1000)
    try:
        return funcao(*args)
    finally:
        vagas.release()


# ---- aquecimento -------------------------------------------------------------------------------------------------
# A primeira comparação depois de ligar o serviço é a lenta: o TensorFlow inicia, os pesos do ArcFace e do RetinaFace
# são lidos (ou baixados, na primeira instalação) e a rede é montada. Aquecer ao ligar tira esse custo da frente do hóspede.
_estado_do_aquecimento = "nao_iniciado"  # nao_iniciado | em_andamento | pronto | falhou


def estado_do_aquecimento():
    return _estado_do_aquecimento


def _carregar_modelos(modelo, detector):
    import numpy as np
    from deepface import DeepFace

    DeepFace.build_model(modelo)  # baixa os pesos, se for a primeira vez
    branco = np.full((224, 224, 3), 127, dtype=np.uint8)
    # Uma comparação de mentira, pelo mesmo caminho da real, monta o detector e a rede. Sem rosto, usa a imagem toda.
    DeepFace.verify(img1_path=branco, img2_path=branco, model_name=modelo, detector_backend=detector,
                    enforce_detection=False, align=False)


def aquecer(vagas, modelo=None, detector=None, carregador=None):
    """Carrega o modelo e o detector segurando a vaga: uma comparação que chegar nesse meio tempo espera na fila.

    Nunca levanta erro: se o aquecimento falhar, o serviço segue e a primeira comparação carrega o que faltar.
    """
    global _estado_do_aquecimento
    _estado_do_aquecimento = "em_andamento"
    inicio = time.monotonic()
    vagas.acquire()
    try:
        (carregador or _carregar_modelos)(modelo or MODELO, detector or DETECTOR)
        _estado_do_aquecimento = "pronto"
        log.info("facial aquecido modelo=%s detector=%s s=%.1f", modelo or MODELO, detector or DETECTOR,
                 time.monotonic() - inicio)
    except Exception as erro:  # só o tipo vai para o log
        _estado_do_aquecimento = "falhou"
        log.warning("facial aquecimento falhou tipo=%s (a primeira comparação vai carregar o modelo)", type(erro).__name__)
    finally:
        vagas.release()


def aquecer_em_segundo_plano(vagas, **opcoes):
    """Começa o aquecimento numa thread e devolve na hora (o serviço já pode receber pedidos, que esperam a vez)."""
    global _estado_do_aquecimento
    _estado_do_aquecimento = "em_andamento"
    fio = threading.Thread(target=aquecer, args=(vagas,), kwargs=opcoes, daemon=True, name="aquecimento-facial")
    fio.start()
    return fio
