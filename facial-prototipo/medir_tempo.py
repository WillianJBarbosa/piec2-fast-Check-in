"""Mede, neste computador, onde o tempo vai na comparação facial (DeepFace: detector + modelo ArcFace).

    python medir_tempo.py                          (usa uma imagem sintética: mede o detector e a rede, não a acurácia)
    python medir_tempo.py --foto minha_selfie.jpg  (também mede o caminho completo, com uma foto SUA)
    python medir_tempo.py --foto minha_selfie.jpg --documento meu_rg_frente.jpg
        (compara a selfie com a foto do documento, como o serviço faz: resultado, razão e tempo)
    python medir_tempo.py --foto selfie.jpg --documento rg.jpg --lado selfie_de_lado.jpg
        (também testa a prova de vida com cada detector; --completo-lento repete a comparação com o RetinaFace)
    python medir_tempo.py --so-comparar --completo-lento --foto minha_selfie.jpg --documento foto_de_outra_pessoa.jpg
        (teste de "pessoa diferente": o resultado esperado é diferente ou revisar, NUNCA compativel)

O RetinaFace gasta de 10 a 15 s por detecção numa CPU comum, e uma comparação faz 4 detecções; o YuNet faz a mesma
detecção em menos de 1 s. Este script mostra as duas opções lado a lado (tempo, resultado e razão).

Imprime só tempos, tamanhos e contagens: nenhuma imagem é gravada ou mostrada. Use apenas fotos suas ou de quem autorizou.
Na 1ª vez o DeepFace pode baixar os pesos dos modelos (isso entra no tempo); rode duas vezes para ver o tempo real.

Para um número limpo, pare os serviços e feche outros programas pesados antes (o scripts/medir-desempenho.bat avisa).
"""
import argparse
import importlib.metadata
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import cv2  # noqa: E402
import numpy as np  # noqa: E402


def agora():
    return time.perf_counter()


def secao(titulo):
    print(f"\n=== {titulo} ===", flush=True)


def linha(texto=""):
    print(texto, flush=True)


def versao(pacote):
    try:
        return importlib.metadata.version(pacote)
    except Exception:
        return "nao instalado"


def falhou(o_que, erro):
    linha(f"  FALHOU {o_que}: {type(erro).__name__}: {str(erro)[:120]}")


def imagem_de_teste(largura, altura):
    """Ruído suave, só para o detector e a rede terem o que processar (não tem rosto)."""
    gerador = np.random.default_rng(1)
    base = gerador.integers(90, 170, (max(2, altura // 8), max(2, largura // 8), 3), dtype=np.uint8)
    return cv2.resize(base, (largura, altura), interpolation=cv2.INTER_CUBIC)


def reduzir(img, largura):
    if img.shape[1] <= largura:
        return img
    return cv2.resize(img, (largura, int(img.shape[0] * largura / img.shape[1])), interpolation=cv2.INTER_AREA)


def repetir(funcao, vezes):
    """Devolve a lista de tempos (s) de `vezes` chamadas seguidas."""
    tempos = []
    for _ in range(vezes):
        t = agora()
        funcao()
        tempos.append(agora() - t)
    return tempos


def formatar(tempos):
    primeiro, resto = tempos[0], tempos[1:]
    if not resto:
        return f"1a vez {primeiro:.1f} s"
    return f"1a vez {primeiro:.1f} s | depois {', '.join(f'{t:.1f}' for t in resto)} s"


# Roda num processo à parte, importando o DeepFace ANTES do TensorFlow (a ordem que o serviço usa).
_TESTE_RETINAFACE = r"""
import time
import cv2
import numpy as np
t = time.perf_counter()
from deepface import DeepFace
img = cv2.resize(np.random.default_rng(1).integers(90, 170, (90, 160, 3), dtype=np.uint8), (1280, 720))
try:
    DeepFace.extract_faces(img_path=img, detector_backend="retinaface", enforce_detection=False, align=False)
    print("RESULTADO OK %.1f" % (time.perf_counter() - t))
except Exception as e:
    print("RESULTADO ERRO %s: %s" % (type(e).__name__, str(e)[:110].replace(chr(10), " ")))
"""


def _rodar_retinaface(ambiente_extra):
    ambiente = {**os.environ, "TF_CPP_MIN_LOG_LEVEL": "3", **ambiente_extra}
    try:
        saida = subprocess.run([sys.executable, "-c", _TESTE_RETINAFACE], env=ambiente, capture_output=True,
                               text=True, timeout=600).stdout
    except Exception as erro:
        return f"ERRO {type(erro).__name__}"
    for l in saida.splitlines():
        if l.startswith("RESULTADO "):
            return l[len("RESULTADO "):]
    return "ERRO sem resposta"


def diagnosticar_retinaface():
    """O RetinaFace é o detector que o serviço usa. Com o Keras 3 ele pode falhar ('KerasTensor cannot be used as input
    to a TensorFlow function'); com TF_USE_LEGACY_KERAS=1 (usa o tf-keras) costuma funcionar. Testa os dois jeitos."""
    secao("RetinaFace: funciona neste ambiente? (o servico usa este detector)")
    normal = _rodar_retinaface({})
    linha(f"  como o servico roda hoje:            {normal}")
    if normal.startswith("OK"):
        return {}
    legado = _rodar_retinaface({"TF_USE_LEGACY_KERAS": "1"})
    linha(f"  com TF_USE_LEGACY_KERAS=1:           {legado}")
    if legado.startswith("OK"):
        linha("  >>> O RetinaFace so funciona com TF_USE_LEGACY_KERAS=1. Avise para eu ajustar o servico.")
        return {"TF_USE_LEGACY_KERAS": "1"}
    linha("  >>> O RetinaFace falhou dos dois jeitos. Envie este texto para eu investigar.")
    return {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--foto", help="uma foto de rosto SUA (opcional): mede também o caminho completo da comparação")
    ap.add_argument("--documento", help="foto da FRENTE do seu documento (com --foto): compara a selfie com ele, como o serviço")
    ap.add_argument("--lado", help="foto sua com o rosto virado de lado (com --foto): testa a prova de vida com cada detector")
    ap.add_argument("--completo-lento", action="store_true", help="repete também a comparação completa com o RetinaFace (~45 s)")
    ap.add_argument("--so-comparar", action="store_true",
                    help="pula a medição de cada detector e da rede: só compara selfie x documento (e a prova de vida, com --lado)")
    ap.add_argument("--rapido", action="store_true", help="só o RetinaFace e o ArcFace")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    os.environ.update(diagnosticar_retinaface())

    secao("Python e bibliotecas")
    linha(f"python {platform.python_version()} {platform.machine()} | {platform.system()} {platform.release()}")
    linha(f"nucleos logicos (os.cpu_count): {os.cpu_count()}")
    for nome in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "TF_NUM_INTRAOP_THREADS", "TF_NUM_INTEROP_THREADS"):
        linha(f"{nome} = {os.environ.get(nome, '(nao definida)')}")
    linha(f"opencv {cv2.__version__} | deepface {versao('deepface')} | tensorflow {versao('tensorflow')} | keras {versao('keras')} | tf-keras {versao('tf-keras')}")
    t0 = agora()
    try:
        from deepface import DeepFace

        linha(f"import deepface (traz o tensorflow junto): {agora() - t0:.1f} s")
    except Exception as erro:
        falhou("deepface", erro)
        return 1

    try:
        import tensorflow as tf

        gpus = tf.config.list_physical_devices("GPU")
        linha(f"tensorflow: placas de video visiveis = {len(gpus)} | threads intra={tf.config.threading.get_intra_op_parallelism_threads()} inter={tf.config.threading.get_inter_op_parallelism_threads()} (0 = automatico)")
        if os.environ.get("OMP_NUM_THREADS") == "1" and (os.cpu_count() or 1) > 2:
            linha("  ATENCAO: OMP_NUM_THREADS=1 limita o calculo a 1 thread e deixa tudo mais lento.")
    except Exception as erro:
        falhou("tensorflow", erro)
        return 1

    secao("Carregar o modelo (acontece uma vez, quando o servico sobe)")
    try:
        t0 = agora()
        DeepFace.build_model("ArcFace")
        linha(f"ArcFace (build_model): {agora() - t0:.1f} s   (se baixou os pesos agora, rode de novo para ver o tempo real)")
    except Exception as erro:
        falhou("ArcFace", erro)

    foto = None
    if args.foto:
        import comparar_rosto

        foto = comparar_rosto._carregar(args.foto)
        linha(f"foto informada: {foto.shape[1]}x{foto.shape[0]} px")
    documento = None
    if args.documento and foto is not None:
        import comparar_rosto

        documento = comparar_rosto._carregar(args.documento)
        linha(f"foto do documento: {documento.shape[1]}x{documento.shape[0]} px")
    webcam = foto if foto is not None else imagem_de_teste(1280, 720)
    pequena = reduzir(webcam, 640)

    if not args.so_comparar:
        secao(f"Detectar rostos (imagem de {webcam.shape[1]}x{webcam.shape[0]} px" + ("" if foto is not None else ", do tamanho de uma foto de webcam") + ")")
        detectores = [("retinaface", webcam, "selfie"), ("retinaface", pequena, "selfie reduzida")]
        if documento is not None:
            detectores.append(("retinaface", documento, "documento"))
        if not args.rapido:
            detectores += [("yunet", webcam, "selfie"), ("opencv", webcam, "selfie")]
        for detector, img, rotulo in detectores:
            try:
                def detectar(d=detector, i=img):
                    return DeepFace.extract_faces(img_path=i, detector_backend=d, enforce_detection=False, align=False)

                resultado = []
                tempos = []
                for _ in range(3):
                    t = agora()
                    resultado = detectar()
                    tempos.append(agora() - t)
                achados = ""
                if foto is not None:
                    achados = f" | rostos achados: {sum(1 for r in resultado if r.get('confidence', 0) > 0.5)}"
                linha(f"  {detector:11s} {img.shape[1]:4d} px ({rotulo}): {formatar(tempos)}{achados}")
            except Exception as erro:
                falhou(f"{detector} {img.shape[1]} px", erro)

        secao("Rede ArcFace (calcular a 'impressao' de um rosto, imagem 224x224)")
        try:
            rosto = imagem_de_teste(224, 224)
            tempos = repetir(lambda: DeepFace.represent(img_path=rosto, model_name="ArcFace", detector_backend="skip", enforce_detection=False), 3)
            linha(f"  represent: {formatar(tempos)}")
        except Exception as erro:
            falhou("represent", erro)

    if foto is not None:
        titulo = "selfie x foto do documento" if documento is not None else "a mesma foto como documento e como selfie: so mede o tempo"
        selfie_bytes = Path(args.foto).read_bytes()  # o servico recebe os bytes da imagem, como aqui
        doc_bytes = Path(args.documento).read_bytes() if documento is not None else selfie_bytes
        lado_bytes = Path(args.lado).read_bytes() if args.lado else None
        if lado_bytes is not None:
            reduzida = cv2.resize(foto, None, fx=0.75, fy=0.75, interpolation=cv2.INTER_AREA)
            controle_bytes = cv2.imencode(".jpg", reduzida)[1].tobytes()
        # YuNet primeiro (rapido); o RetinaFace so com --completo-lento, porque cada rodada leva uns 45 s.
        completos = [("yunet", 2)] + ([("retinaface", 1)] if args.completo_lento else [])
        for detector, repeticoes in completos:
            secao(f"Caminho completo do servico, detector {detector} ({titulo})")
            try:
                import comparar_rosto

                for n in range(1, repeticoes + 1):
                    t = agora()
                    with comparar_rosto.cache_de_deteccoes():
                        r = comparar_rosto.comparar(doc_bytes, selfie_bytes, modelo="ArcFace", detector=detector)
                    extra = f", razao {r['razao']}" if "razao" in r else ""
                    extra += f", motivo: {r['motivo']}" if "motivo" in r else ""
                    linha(f"  comparacao {n}: {agora() - t:.1f} s (resultado: {r.get('resultado')}{extra})")
            except Exception as erro:
                falhou(f"comparacao completa com {detector}", erro)

        if lado_bytes is not None:
            secao("Prova de vida: selfie x foto de lado, por detector (so numeros da variacao, nenhuma imagem)")
            for detector in ("yunet", "retinaface"):
                try:
                    import comparar_rosto
                    import vivacidade

                    t = agora()
                    with comparar_rosto.cache_de_deteccoes():
                        pose_a = vivacidade.medir_pose(selfie_bytes, detector)
                        pose_b = vivacidade.medir_pose(lado_bytes, detector)
                        pose_c = vivacidade.medir_pose(controle_bytes, detector)
                    moveu, indices = vivacidade.houve_movimento(pose_a, pose_b)
                    moveu_c, indices_c = vivacidade.houve_movimento(pose_a, pose_c)
                    linha(f"  {detector:11s} {agora() - t:5.1f} s | houve movimento: {moveu} | {indices} "
                          f"(limites: olhos {vivacidade.MIN_VARIACAO_OLHOS}, deslocamento {vivacidade.MIN_DESLOCAMENTO})")
                    linha(f"              selfie: razao_olhos {pose_a['razao_olhos']:.3f}, desvio {pose_a['desvio']:+.3f} | "
                          f"de lado: razao_olhos {pose_b['razao_olhos']:.3f}, desvio {pose_b['desvio']:+.3f}")
                    linha(f"              controle (a mesma selfie reduzida a 75%, nao deve contar como movimento): "
                          f"houve movimento: {moveu_c} | {indices_c}")
                except Exception as erro:
                    falhou(f"prova de vida com {detector}", erro)

    secao("Fim")
    linha("Envie este texto inteiro (nao contem dados pessoais).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
