"""Prova de vida simples (M19): o hóspede olha para a tela e depois vira o rosto; o sistema confere se houve movimento.

Não é uma prova de vida forte. Ela dificulta o caso mais simples (mostrar UMA foto parada para a câmera),
mas não impede um vídeo, uma máscara ou uma foto movida na frente da câmera. Por isso o resultado só pode
PIORAR a decisão para "revisar" (o recepcionista confere pessoalmente) e nunca aprova ninguém sozinho.

Como mede: acha o rosto e os dois olhos nas duas fotos e compara dois números que mudam quando a cabeça vira:
  - a distância entre os olhos em relação à largura do rosto (diminui quando o rosto vira de lado);
  - o deslocamento do ponto médio dos olhos em relação ao centro da caixa do rosto.
Os limites abaixo são um ponto de partida: ajuste com testar_vivacidade.py usando fotos suas.

    python testar_vivacidade.py frente.jpg virado.jpg
"""
import math
import os
import sys

# Variação mínima para considerar que houve movimento. Podem ser trocadas por variável de ambiente.
MIN_VARIACAO_OLHOS = float(os.environ.get("FACIAL_VIDA_MIN_OLHOS", 0.12))   # 12% a menos/mais na distância entre os olhos
MIN_DESLOCAMENTO = float(os.environ.get("FACIAL_VIDA_MIN_DESLOCAMENTO", 0.06))  # 6% da largura do rosto


class SemPontosDoRosto(Exception):
    """O detector achou o rosto, mas não os dois olhos."""


def pose_de(area):
    """Calcula os índices a partir da área do rosto do detector: {x, y, w, h, left_eye, right_eye}."""
    olho_e, olho_d = area.get("left_eye"), area.get("right_eye")
    w, h = area.get("w", 0), area.get("h", 0)
    if not olho_e or not olho_d or w <= 0 or h <= 0:
        raise SemPontosDoRosto()
    distancia = math.hypot(olho_e[0] - olho_d[0], olho_e[1] - olho_d[1])
    if distancia <= 0:
        raise SemPontosDoRosto()
    meio_x = (olho_e[0] + olho_d[0]) / 2
    return {
        "razao_olhos": distancia / w,
        "desvio": (meio_x - (area["x"] + w / 2)) / w,
    }


def medir_pose(imagem_bytes, detector):
    """Pose do maior rosto da imagem (usa o DeepFace, importado só aqui)."""
    import cv2
    import numpy as np
    from comparar_rosto import RostoNaoDetectado, achar_rostos, detector_reserva

    img = cv2.imdecode(np.frombuffer(imagem_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Não consegui abrir a imagem enviada.")
    try:
        # Mesma detecção da comparação principal: dentro de comparar_rosto.cache_de_deteccoes() não se repete.
        rostos = achar_rostos(img, detector)
    except ValueError:
        reserva = detector_reserva(detector)  # o detector rápido não achou: tenta o de reserva (se houver)
        if reserva is None:
            raise RostoNaoDetectado("foto da prova de vida") from None
        try:
            rostos = achar_rostos(img, reserva)
        except ValueError:
            raise RostoNaoDetectado("foto da prova de vida") from None
    maior = max(rostos, key=lambda r: r["facial_area"]["w"] * r["facial_area"]["h"])["facial_area"]
    return pose_de(maior)


def houve_movimento(pose_a, pose_b, min_olhos=None, min_desloc=None):
    """Compara as duas poses. Devolve (houve_movimento, {indices}). Não usa nenhuma imagem."""
    min_olhos = MIN_VARIACAO_OLHOS if min_olhos is None else min_olhos
    min_desloc = MIN_DESLOCAMENTO if min_desloc is None else min_desloc
    variacao_olhos = abs(pose_b["razao_olhos"] / pose_a["razao_olhos"] - 1)
    deslocamento = abs(pose_b["desvio"] - pose_a["desvio"])
    indices = {"variacao_olhos": round(variacao_olhos, 3), "deslocamento": round(deslocamento, 3)}
    return (variacao_olhos >= min_olhos or deslocamento >= min_desloc), indices


def avaliar(selfie, movimento, detector, comparador, medidor=medir_pose):
    """Confere as duas fotos da prova de vida.

    `comparador(selfie, movimento)` deve devolver o dicionário de comparar_rosto.comparar (mesma pessoa?).
    Devolve {"confirmada": bool, "motivo": texto ou None}. Nunca levanta por falta de rosto: vira "não confirmada".
    """
    from comparar_rosto import RostoNaoDetectado

    try:
        pose_a = medidor(selfie, detector)
        pose_b = medidor(movimento, detector)
    except RostoNaoDetectado:
        return {"confirmada": False, "motivo": "prova de vida: rosto não detectado em uma das fotos"}
    except SemPontosDoRosto:
        return {"confirmada": False, "motivo": "prova de vida: não consegui medir o movimento (olhos não detectados)"}

    mesma = comparador(selfie, movimento)
    if mesma.get("resultado") == "diferente":
        return {"confirmada": False, "motivo": "prova de vida: as duas fotos parecem ser de pessoas diferentes"}
    moveu, _ = houve_movimento(pose_a, pose_b)
    if not moveu:
        return {"confirmada": False, "motivo": "prova de vida: não houve movimento entre as duas fotos"}
    return {"confirmada": True, "motivo": None}


def main():
    """Mostra os índices de duas fotos suas, para escolher os limites."""
    if len(sys.argv) < 3:
        print(__doc__)
        return
    detector = os.environ.get("FACIAL_DETECTOR", "retinaface")
    poses = []
    for caminho in sys.argv[1:3]:
        with open(caminho, "rb") as f:
            poses.append(medir_pose(f.read(), detector))
    moveu, indices = houve_movimento(*poses)
    print(f"Foto 1: {poses[0]}\nFoto 2: {poses[1]}\nVariação: {indices}\nHouve movimento: {moveu}")


if __name__ == "__main__":
    main()
