"""Mede, neste computador, onde o tempo vai na leitura do documento (OCR com EasyOCR).

    python medir_tempo.py              (leva alguns minutos; a 1ª vez pode baixar os modelos do EasyOCR)
    python medir_tempo.py --rapido     (menos variantes)
    python medir_tempo.py --amostra cnh_nova_foto.jpg
    python medir_tempo.py --canvas     (decide se dá para reduzir a imagem da detecção: veja abaixo)
    python medir_tempo.py --canvas --frente minha_frente.jpg --verso meu_verso.jpg   (com um documento SEU de verdade)
    python medir_tempo.py --canvas --frente f.jpg --verso v.jpg --esperado meu_rg_esperado.json
        (o JSON tem nome, cpf, data_nascimento AAAA-MM-DD e numero_documento do SEU documento: o script diz quantos campos
         acertou e quais errou, só pelo nome do campo, sem mostrar valores)

A detecção de texto é a parte lenta (mais de 80% do tempo). `--canvas` compara o padrão com OCR_CANVAS_SIZE=1600 e 1280 em
cada documento e diz, no fim, qual valor (se algum) manteve todos os campos iguais. Os documentos fictícios do projeto são
fotos pequenas; a decisão só é confiável com fotos reais, do tamanho que a câmera do totem entrega: use --frente e --verso
com fotos de um documento seu (ou de quem autorizou). Elas são lidas só na memória; nada é gravado nem mostrado.

Usa documentos FICTÍCIOS (gerados por gerar_documentos_ficticios.py, em amostras/ se ainda não existirem). Monta a
imagem como o totem faz (frente e verso empilhados, 1600 px de largura). Imprime só tempos, tamanhos e "igual/DIFERENTE":
nenhum valor lido é mostrado e nada é gravado.

Para um número limpo, pare os serviços e feche outros programas pesados antes (o scripts/medir-desempenho.bat avisa).
"""
import argparse
import contextlib
import importlib.metadata
import os
import platform
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import extrator  # noqa: E402
import ocr_motor  # noqa: E402

CAMPOS = ("nome", "cpf", "data_nascimento", "numero_documento")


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


def normalizar(valor):
    texto = unicodedata.normalize("NFD", str(valor or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^0-9A-Z]", "", texto.upper())


def campos_lidos(linhas):
    r = extrator.extrair(linhas)
    return {k: (r["campos"][k] or {}).get("valor") for k in CAMPOS}


def comparar_campos(lidos, referencia):
    return [k for k in CAMPOS if normalizar(lidos.get(k)) != normalizar(referencia.get(k))]


@contextlib.contextmanager
def sem_denoise():
    """Troca o filtro de ruído (o passo mais caro do preparo) por um que não faz nada, só durante o bloco."""
    original = cv2.fastNlMeansDenoising
    cv2.fastNlMeansDenoising = lambda src, dst=None, *a, **k: src
    try:
        yield
    finally:
        cv2.fastNlMeansDenoising = original


def _a_1600(img):
    altura, largura = img.shape[:2]
    if largura == 1600:
        return img
    return cv2.resize(img, (1600, max(1, int(altura * 1600 / largura))),
                      interpolation=cv2.INTER_AREA if largura > 1600 else cv2.INTER_CUBIC)


def empilhar_como_o_totem(frente, verso=None):
    """O totem junta frente (em cima) e verso (embaixo) numa imagem só, cada uma com 1600 px de largura.
    Sem verso informado, a mesma foto faz as duas metades."""
    return np.vstack([_a_1600(frente), _a_1600(verso if verso is not None else frente)])


def ler(img, largura_alvo=1800, denoise=True, **opcoes):
    """Devolve (linhas, preparo_s, leitura_s)."""
    t0 = agora()
    with contextlib.nullcontext() if denoise else sem_denoise():
        preparada = ocr_motor.preparar(img, largura_alvo=largura_alvo)
    t1 = agora()
    linhas = ocr_motor._linhas_easyocr(preparada, **opcoes)
    return linhas, t1 - t0, agora() - t1


def informacoes_do_computador():
    secao("Python e bibliotecas")
    linha(f"python {platform.python_version()} {platform.machine()} | {platform.system()} {platform.release()}")
    linha(f"nucleos logicos (os.cpu_count): {os.cpu_count()}")
    for nome in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "EASYOCR_MODULE_PATH", "OCR_CANVAS_SIZE"):
        linha(f"{nome} = {os.environ.get(nome, '(nao definida)')}")
    linha(f"opencv {cv2.__version__} | threads do opencv: {cv2.getNumThreads()} | otimizado: {cv2.useOptimized()}")
    linha(f"easyocr {versao('easyocr')} | torch {versao('torch')} | numpy {np.__version__}")
    t0 = agora()
    try:
        import torch

        linha(f"import torch: {agora() - t0:.1f} s")
        linha(f"torch: threads={torch.get_num_threads()} interop={torch.get_num_interop_threads()} cuda={torch.cuda.is_available()}"
              + (f" placa={torch.cuda.get_device_name(0)}" if torch.cuda.is_available() else ""))
        if torch.get_num_threads() == 1 and (os.cpu_count() or 1) > 2:
            linha("  ATENCAO: o torch esta usando 1 thread so; isso deixa a leitura varias vezes mais lenta.")
        return torch
    except Exception as erro:
        falhou("torch", erro)
        return None


def escolher_amostra(nome):
    pasta = AQUI / "amostras"
    fotos = sorted(pasta.glob("*_foto.jpg"))
    if not fotos:
        linha("Sem documentos de teste em amostras/: gerando os fictícios (gerar_documentos_ficticios.py)...")
        subprocess.run([sys.executable, str(AQUI / "gerar_documentos_ficticios.py"), "--saida", str(pasta)],
                       check=True, stdout=subprocess.DEVNULL)
        fotos = sorted(pasta.glob("*_foto.jpg"))
    if nome:
        escolhida = pasta / nome
        if not escolhida.exists():
            raise SystemExit(f"Nao achei {nome} em amostras/.")
        return escolhida, pasta
    preferida = [f for f in fotos if f.name.startswith("cnh_nova")]
    return (preferida or fotos)[0], pasta


def gabarito_de(pasta, arquivo):
    import json

    try:
        g = json.loads((pasta / "gabarito.json").read_text(encoding="utf-8"))
        return g.get(arquivo)
    except Exception:
        return None


def validar_canvas(documentos):
    """documentos: lista de (nome, imagem_empilhada, gabarito ou None, real). Compara o padrão com canvas 1600 e 1280."""
    secao("Reduzir a imagem da detecção (canvas_size): tempo e campos lidos")
    tamanhos = (None, 1600, 1280)
    totais = {t: 0.0 for t in tamanhos}
    iguais = {t: 0 for t in tamanhos[1:]}
    feitos = 0
    com_erro_no_padrao = 0
    for nome, imagem, gabarito, _real in documentos:
        try:
            colunas, lidos_por_tamanho, erradas_do_padrao = [], {}, []
            for tamanho in tamanhos:
                opcoes = {"canvas_size": tamanho} if tamanho else {}
                linhas, preparo, leitura = ler(imagem, **opcoes)
                lidos_por_tamanho[tamanho] = campos_lidos(linhas)
                totais[tamanho] += preparo + leitura
                referencia = gabarito if gabarito else lidos_por_tamanho[None]
                erradas = comparar_campos(lidos_por_tamanho[tamanho], referencia)
                if tamanho is None:
                    erradas_do_padrao = erradas
                    if gabarito and erradas:
                        com_erro_no_padrao += 1
                    estado = (f"{len(CAMPOS) - len(erradas)}/{len(CAMPOS)} certos" + (f" (erra: {','.join(erradas)})" if erradas else "")) if gabarito else "(referencia)"
                else:
                    # Com gabarito, só conta como diferença um campo que o padrão acertava e o tamanho menor errou.
                    novas = [k for k in erradas if k not in erradas_do_padrao]
                    estado = ("igual" if not novas else "DIFERENTE em " + ",".join(novas))
                    if not novas:
                        iguais[tamanho] += 1
                colunas.append(f"{'padrao' if tamanho is None else tamanho}: {preparo + leitura:4.1f} s {estado}")
            linha("  " + f"{nome:24s} " + " | ".join(colunas))
            feitos += 1
        except Exception as erro:
            falhou(nome, erro)
    if not feitos:
        return
    secao("Resumo da redução")
    for tamanho in tamanhos[1:]:
        ganho = 100 * (1 - totais[tamanho] / totais[None]) if totais[None] else 0
        linha(f"  canvas_size={tamanho}: {ganho:.0f}% mais rápido; campos iguais em {iguais[tamanho]} de {feitos} documentos")
    boas = [t for t in sorted(tamanhos[1:]) if iguais[t] == feitos]
    if boas:
        linha(f"RECOMENDACAO: OCR_CANVAS_SIZE={boas[0]} manteve todos os campos nestes {feitos} documentos."
              + ("" if any(real for _, _, _, real in documentos) else " (Só fictícios: confirme também com um documento real, --frente/--verso.)"))
    else:
        linha("RECOMENDACAO: manter o padrão (nenhum tamanho menor manteve todos os campos).")
    if com_erro_no_padrao:
        linha(f"ATENCAO: no padrão o OCR já errou campos em {com_erro_no_padrao} documento(s) (veja 'erra:'): a comparação só mostra que "
              "reduzir não piorou, não que a leitura está certa.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rapido", action="store_true", help="só a leitura padrão e duas variantes")
    ap.add_argument("--amostra", help="nome de um arquivo de amostras/ (padrão: uma CNH nova 'foto de celular')")
    ap.add_argument("--canvas", action="store_true", help="compara o padrão com canvas_size 1600 e 1280 (campos iguais? quanto mais rápido?)")
    ap.add_argument("--frente", help="foto da frente de um documento SEU (em vez dos fictícios)")
    ap.add_argument("--verso", help="foto do verso do mesmo documento (opcional)")
    ap.add_argument("--esperado", help="JSON com os valores certos desse documento (nome, cpf, data_nascimento, numero_documento)")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    torch = informacoes_do_computador()

    secao("Documento de teste")
    gabarito = None
    if args.frente:
        original = ocr_motor.carregar_imagem(args.frente)
        verso = ocr_motor.carregar_imagem(args.verso) if args.verso else None
        imagem = empilhar_como_o_totem(original, verso)
        nome_da_amostra = "documento informado"
        if args.esperado:
            import json

            gabarito = json.loads(Path(args.esperado).read_text(encoding="utf-8"))
        linha(f"frente {original.shape[1]}x{original.shape[0]} px" + (f", verso {verso.shape[1]}x{verso.shape[0]} px" if verso is not None else ", sem verso")
              + f"; imagem do totem {imagem.shape[1]}x{imagem.shape[0]} px")
    else:
        arquivo, pasta = escolher_amostra(args.amostra)
        gabarito = gabarito_de(pasta, arquivo.name)
        original = ocr_motor.carregar_imagem(str(arquivo))
        imagem = empilhar_como_o_totem(original)
        nome_da_amostra = arquivo.name
        linha(f"{arquivo.name}: original {original.shape[1]}x{original.shape[0]} px; imagem do totem (frente+verso) {imagem.shape[1]}x{imagem.shape[0]} px")

    secao("Carregar o EasyOCR (acontece uma vez, quando o servico sobe)")
    t0 = agora()
    try:
        import easyocr  # noqa: F401

        linha(f"import easyocr: {agora() - t0:.1f} s")
        t0 = agora()
        ocr_motor._leitor()
        linha(f"carregar os modelos (Reader): {agora() - t0:.1f} s   (se baixou modelos agora, rode de novo para ver o tempo real)")
        t0 = agora()
        ocr_motor.aquecer("easyocr")
        linha(f"leitura de aquecimento (frase curta): {agora() - t0:.1f} s")
    except Exception as erro:
        falhou("EasyOCR (instale com pip install -r requirements.txt)", erro)
        return 1

    if args.canvas:
        if args.frente:
            documentos = [(nome_da_amostra, imagem, gabarito, True)]
        else:
            pasta = AQUI / "amostras"
            escolhidos = [arquivo] if args.amostra else sorted(pasta.glob("*_foto.jpg"))
            documentos = [(f.name, empilhar_como_o_totem(ocr_motor.carregar_imagem(str(f))), gabarito_de(pasta, f.name), False) for f in escolhidos]
        validar_canvas(documentos)
        return 0

    secao("Preparo da imagem, passo a passo (padrao do servico)")
    try:
        t = agora()
        img = imagem
        if img.shape[1] < 1800:
            f = 1800 / img.shape[1]
            img = cv2.resize(img, (int(img.shape[1] * f), int(img.shape[0] * f)), interpolation=cv2.INTER_CUBIC)
        linha(f"  ampliar para 1800 px de largura: {agora() - t:.2f} s -> {img.shape[1]}x{img.shape[0]}")
        t = agora()
        img = ocr_motor.endireitar(img)
        linha(f"  endireitar (procura a inclinacao): {agora() - t:.2f} s")
        cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        t = agora()
        cinza = cv2.fastNlMeansDenoising(cinza, None, 10, 7, 21)
        linha(f"  tirar ruido (fastNlMeansDenoising): {agora() - t:.2f} s")
        t = agora()
        cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(cinza)
        linha(f"  contraste (CLAHE): {agora() - t:.2f} s")
    except Exception as erro:
        falhou("preparo", erro)

    secao("Leitura do texto: deteccao x reconhecimento (padrao do servico)")
    try:
        preparada = ocr_motor.preparar(imagem)
        leitor = ocr_motor._leitor()
        for n in (1, 2):
            t = agora()
            horizontais, livres = leitor.detect(preparada)
            t_det = agora() - t
            t = agora()
            leitor.recognize(preparada, horizontais[0], livres[0])
            t_rec = agora() - t
            linha(f"  leitura {n}: detectar onde ha texto {t_det:.1f} s | reconhecer as {len(horizontais[0]) + len(livres[0])} caixas {t_rec:.1f} s")
    except Exception as erro:
        falhou("deteccao/reconhecimento", erro)

    secao("Variantes (tempo e se os campos lidos continuam iguais ao padrao)")
    padrao_lidos = None
    resultados = []
    variantes = [
        ("padrao (como no servico)", {}),
        ("padrao, 2a vez", {}),
        ("sem tirar ruido", {"denoise": False}),
        ("canvas_size=1600", {"canvas_size": 1600}),
        ("canvas_size=1280", {"canvas_size": 1280}),
        ("sem ruido + canvas 1600", {"denoise": False, "canvas_size": 1600}),
        ("sem ampliar (largura 1400)", {"largura_alvo": 1400}),
    ]
    if args.rapido:
        variantes = [variantes[0], variantes[2], variantes[3]]
    for nome, opcoes in variantes:
        try:
            linhas, preparo, leitura = ler(imagem, **opcoes)
            lidos = campos_lidos(linhas)
            if padrao_lidos is None:
                padrao_lidos = lidos
                igual = "(referencia)"
            else:
                dif = comparar_campos(lidos, padrao_lidos)
                igual = "igual ao padrao" if not dif else "DIFERENTE em: " + ", ".join(dif)
            certos = ""
            if gabarito:
                erradas_g = comparar_campos(lidos, gabarito)
                certos = f" | acertos no gabarito: {len(CAMPOS) - len(erradas_g)}/{len(CAMPOS)}" + (f" (erra: {','.join(erradas_g)})" if erradas_g else "")
            linha(f"  {nome:30s} preparo {preparo:5.1f} s + leitura {leitura:5.1f} s = {preparo + leitura:5.1f} s | {igual}{certos}")
            resultados.append((nome, preparo + leitura))
        except Exception as erro:
            falhou(nome, erro)

    if torch is not None and torch.cuda.is_available():
        secao("Placa de video (CUDA)")
        try:
            import easyocr

            t0 = agora()
            gpu = easyocr.Reader(["pt"], gpu=True, verbose=False)
            linha(f"carregar com GPU: {agora() - t0:.1f} s")
            preparada = ocr_motor.preparar(imagem)
            for n in (1, 2):
                t = agora()
                gpu.readtext(preparada)
                linha(f"  leitura {n} com GPU: {agora() - t:.1f} s")
        except Exception as erro:
            falhou("GPU", erro)

    secao("Resumo")
    if resultados:
        linha(f"leitura de um documento como o do totem, no padrao de hoje: {resultados[0][1]:.1f} s")
        melhor = min(resultados[1:], key=lambda r: r[1], default=None)
        if melhor:
            linha(f"variante mais rapida testada: {melhor[0]} ({melhor[1]:.1f} s) - so vale se os campos ficaram iguais")
    linha("Envie este texto inteiro (nao contem dados pessoais).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
