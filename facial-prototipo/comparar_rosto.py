"""Compara o rosto da foto do documento com o rosto de uma selfie.

    python comparar_rosto.py amostras/documento.png amostras/selfie.jpg

Resultado: compativel, revisar ou diferente (veja decisao.py). Se não achar
rosto em uma das imagens, devolve "revisar": nunca reprova sozinho.
Use apenas fotos suas ou de pessoas que autorizaram.
"""
import argparse
import contextlib
import contextvars
import hashlib
import json
import logging
import os
import sys

import cv2
import numpy as np

from decisao import classificar


log = logging.getLogger("facial")


class RostoNaoDetectado(Exception):
    def __init__(self, onde):
        super().__init__(f"rosto não detectado em {onde}")
        self.onde = onde


def _carregar(origem):
    """Abre a imagem a partir de um caminho ou dos próprios bytes (usado pelo facial-servico, sem passar por disco)."""
    if isinstance(origem, (bytes, bytearray)):
        img = cv2.imdecode(np.frombuffer(origem, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Não consegui abrir a imagem enviada.")
        return img
    img = cv2.imdecode(np.fromfile(origem, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Não consegui abrir a imagem: {origem}")
    return img


# Cache das detecções de UMA verificação. A comparação e a prova de vida olham as mesmas fotos (a selfie é detectada
# na comparação com o documento, de novo na prova de vida e mais uma vez na comparação entre as duas selfies), e cada
# detecção do RetinaFace custa segundos num computador comum. Dentro do bloco `cache_de_deteccoes()` a mesma imagem
# é detectada uma vez só. O cache vive só na memória, só dentro do bloco, e é descartado ao sair dele.
_cache_de_rostos = contextvars.ContextVar("cache_de_rostos", default=None)
_SEM_ROSTO = object()


@contextlib.contextmanager
def cache_de_deteccoes():
    token = _cache_de_rostos.set({})
    try:
        yield
    finally:
        _cache_de_rostos.reset(token)  # descarta as detecções (dado biométrico) junto com o bloco


def achar_rostos(img, detector):
    """Os rostos da imagem (DeepFace.extract_faces, sem alinhar). Levanta ValueError se não houver rosto.

    Dentro de `cache_de_deteccoes()`, a mesma imagem com o mesmo detector só é detectada uma vez (inclusive o "sem rosto").
    """
    from deepface import DeepFace

    cache = _cache_de_rostos.get()
    chave = None
    if cache is not None:
        chave = (detector, img.shape, hashlib.blake2b(img.tobytes(), digest_size=16).digest())
        if chave in cache:
            if cache[chave] is _SEM_ROSTO:
                raise ValueError("rosto não detectado")
            return cache[chave]
    try:
        rostos = DeepFace.extract_faces(img_path=img, detector_backend=detector,
                                        enforce_detection=True, align=False)
    except ValueError as erro:
        # "Face could not be detected" é o caso normal (foto sem rosto). Qualquer outra mensagem é suspeita: um detector
        # quebrado (ex.: RetinaFace com o Keras 3) também levanta ValueError e viraria "rosto não detectado" em toda
        # comparação. O texto vem do DeepFace (nunca da imagem), então vai para o log para a causa aparecer.
        if "detected" not in str(erro).lower():
            log.warning("deteccao de rosto: ValueError que nao e 'sem rosto' (detector=%s): %s", detector, str(erro)[:160])
        if cache is not None:
            cache[chave] = _SEM_ROSTO
        raise
    if cache is not None:
        cache[chave] = rostos
    return rostos


def detector_reserva(detector):
    """Detector para tentar quando o principal não acha rosto (variável FACIAL_DETECTOR_RESERVA), ou None.

    Serve para usar um detector rápido (yunet) no dia a dia sem perder os casos difíceis: se ele não achar o rosto,
    a comparação é refeita com o detector lento e mais tolerante (retinaface), como era antes. Lido a cada chamada.
    """
    reserva = os.environ.get("FACIAL_DETECTOR_RESERVA", "").strip().lower()
    return reserva if reserva and reserva != str(detector).strip().lower() else None


# Nota (de 0 a 1) a partir da qual o detector "tem certeza" de que é um rosto; um rosto de frente, bem iluminado, passa
# de 0,99. Abaixo da primeira, a foto do documento pode estar deitada e vale tentar girar; a segunda encerra a busca.
_CONFIANCA_BOA = 0.9
_CONFIANCA_OTIMA = 0.97
_GIROS = (cv2.ROTATE_90_COUNTERCLOCKWISE, cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_180)
_NOME_DO_GIRO = {cv2.ROTATE_90_COUNTERCLOCKWISE: "90 graus anti-horario", cv2.ROTATE_90_CLOCKWISE: "90 graus horario",
                 cv2.ROTATE_180: "180 graus"}


def _nota_do_maior_rosto(rostos):
    """Nota do detector para o maior rosto (1.0 quando o detector não informa nota)."""
    maior = max(rostos, key=lambda r: r["facial_area"]["w"] * r["facial_area"]["h"])
    nota = maior.get("confidence")
    return float(nota) if isinstance(nota, (int, float, np.floating)) else 1.0


def _rosto_em_pe(img, detector):
    """Devolve (imagem, rostos) na orientação em que o rosto aparece em pé. Levanta ValueError se não achar rosto.

    Em alguns RGs a foto é impressa deitada (a cabeça virada para o lado, como no RG antigo de Pernambuco, em que o lado
    da digital traz a foto girada em 90 graus), e o detector não acha, ou acha com pouca certeza, um rosto deitado.
    Primeiro tenta como veio. Se o rosto sair com boa nota, acabou (documento normal: nenhuma detecção a mais). Senão
    gira 90 graus para cada lado e de ponta-cabeça, e fica com a orientação de maior nota."""
    melhor = None
    for giro in (None, *_GIROS):
        girada = img if giro is None else cv2.rotate(img, giro)
        try:
            rostos = achar_rostos(girada, detector)
        except ValueError:
            continue
        nota = _nota_do_maior_rosto(rostos)
        if nota >= (_CONFIANCA_BOA if giro is None else _CONFIANCA_OTIMA):
            _avisar_giro(giro, nota)
            return girada, rostos
        if melhor is None or nota > melhor[0]:
            melhor = (nota, girada, rostos, giro)
    if melhor is None:
        raise ValueError("rosto não detectado")
    _avisar_giro(melhor[3], melhor[0])
    return melhor[1], melhor[2]


def _avisar_giro(giro, nota):
    """Registra no log (só o giro e a nota, nada da pessoa) quando a foto do documento precisou ser girada."""
    if giro is not None:
        log.info("foto do documento girada (%s) para achar o rosto, nota %.2f", _NOME_DO_GIRO[giro], nota)


def _recortar_rosto(img, detector, onde, altura_minima=300, girar=False):
    """Acha o maior rosto da imagem e recorta com folga. A foto do documento é pequena, então amplia.

    Com `girar` (só a foto do documento), o rosto deitado também é achado: veja `_rosto_em_pe`."""
    try:
        if girar:
            img, rostos = _rosto_em_pe(img, detector)
        else:
            rostos = achar_rostos(img, detector)
    except ValueError:
        raise RostoNaoDetectado(onde) from None
    maior = max(rostos, key=lambda r: r["facial_area"]["w"] * r["facial_area"]["h"])["facial_area"]
    x, y, w, h = maior["x"], maior["y"], maior["w"], maior["h"]
    folga = int(0.25 * max(w, h))
    recorte = img[max(0, y - folga): y + h + folga, max(0, x - folga): x + w + folga]
    if recorte.shape[0] < altura_minima:
        fator = altura_minima / recorte.shape[0]
        recorte = cv2.resize(recorte, None, fx=fator, fy=fator, interpolation=cv2.INTER_CUBIC)
    return recorte


def verificar_deepface(documento, selfie, modelo, detector, metrica):
    """Devolve (distancia, limiar_do_modelo). Sem rosto com o detector principal, tenta o de reserva (se houver)."""
    try:
        return _verificar_com(documento, selfie, modelo, detector, metrica)
    except RostoNaoDetectado as erro:
        reserva = detector_reserva(detector)
        if reserva is None:
            raise
        log.info("detector %s nao achou rosto (%s): repetindo a comparacao com o detector de reserva %s",
                 detector, erro.onde, reserva)
        return _verificar_com(documento, selfie, modelo, reserva, metrica)


def _verificar_com(documento, selfie, modelo, detector, metrica):
    from deepface import DeepFace

    rosto_doc = _recortar_rosto(_carregar(documento), detector, "documento", girar=True)
    rosto_selfie = _recortar_rosto(_carregar(selfie), detector, "selfie")
    r = DeepFace.verify(img1_path=rosto_doc, img2_path=rosto_selfie, model_name=modelo,
                        detector_backend=detector, distance_metric=metrica,
                        enforce_detection=False, align=True)
    return float(r["distance"]), float(r["threshold"])


def comparar(documento, selfie, modelo="Facenet512", detector="retinaface", metrica="cosine",
             limiar=None, verificador=verificar_deepface):
    base = {"modelo": modelo, "detector": detector, "metrica": metrica}
    try:
        distancia, limiar_modelo = verificador(documento, selfie, modelo, detector, metrica)
    except RostoNaoDetectado as erro:
        return {**base, "resultado": "revisar", "motivo": str(erro)}
    limiar = limiar if limiar else limiar_modelo
    return {**base, "resultado": classificar(distancia, limiar), "distancia": round(distancia, 4),
            "limiar": round(limiar, 4), "razao": round(distancia / limiar, 3)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("documento")
    ap.add_argument("selfie")
    ap.add_argument("--modelo", default="Facenet512", help="Facenet512, ArcFace, VGG-Face, ...")
    ap.add_argument("--detector", default="retinaface", help="retinaface, mtcnn, opencv, ...")
    ap.add_argument("--metrica", default="cosine", choices=["cosine", "euclidean", "euclidean_l2"])
    ap.add_argument("--limiar", type=float, help="troca o limiar padrão do modelo")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    print(json.dumps(comparar(args.documento, args.selfie, args.modelo, args.detector, args.metrica,
                              args.limiar), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
