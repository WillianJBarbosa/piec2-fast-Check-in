"""Mostra o que o OCR realmente enxerga nas fotos de um documento, do jeito que o totem as envia.

    python diagnosticar_leitura.py                    (todos os pares <nome>_frente.jpg + <nome>_verso.jpg de amostras/)
    python diagnosticar_leitura.py --so meu_rg        (só esse documento)
    python diagnosticar_leitura.py --saida ../medir-leitura.txt
    python diagnosticar_leitura.py --capturas 2 --como meu_rg   (as 2 últimas imagens que o totem enviou, gravadas em
                                                      amostras/capturas/ quando o scripts/depurar-ocr.bat está ligado, conferidas
                                                      com amostras/meu_rg_esperado.json)
    python diagnosticar_leitura.py --imagem foto.jpg  (uma imagem que já está pronta, empilhada como o totem envia)

O totem junta a frente (em cima) e o verso (embaixo) numa imagem só, com 1600 px de largura, e manda para o serviço de OCR.
Este script monta a mesma imagem (inclusive o JPEG com qualidade 90 do totem) e lê em quatro configurações:

    1. empilhada, detecção em 1600 px (o OCR_CANVAS_SIZE=1600 do scripts/ativar-ocr-rapido.bat);
    2. empilhada, detecção em 2000 px;
    3. empilhada, detecção em 2560 px (o padrão do EasyOCR, sem redução);
    4. frente e verso lidos separadamente, detecção em 1600 px.

Uma imagem pronta (--imagem, --capturas) só é lida nas três primeiras, sem ser empilhada de novo.
Para cada uma mostra o tempo, os quatro campos que o extrator tirou, as linhas que o OCR devolveu e cada pedaço de texto
com posição, altura e confiança. Se existir <nome>_esperado.json (nome, cpf, data_nascimento AAAA-MM-DD e
numero_documento), diz quais campos acertou e quais errou.

ATENÇÃO: o arquivo de saída traz os dados do documento lido (é para você me mandar, ou para ler aqui). Use só documentos
seus ou de quem autorizou, e apague a saída depois. A pasta amostras/ e os medir-*.txt não vão para o GitHub.
"""
import argparse
import re
import sys
import time
import unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import cv2  # noqa: E402

import extrator  # noqa: E402
import ocr_motor  # noqa: E402
from medir_tempo import empilhar_como_o_totem  # noqa: E402

CAMPOS = ("nome", "cpf", "data_nascimento", "numero_documento")
CONFIGURACOES = (
    ("empilhada, detecção em 1600 px (como está hoje, com o ativar-ocr-rapido)", "empilhada", 1600),
    ("empilhada, detecção em 2000 px", "empilhada", 2000),
    ("empilhada, detecção em 2560 px (padrão do EasyOCR, sem redução)", "empilhada", 2560),
    ("frente e verso separados, detecção em 1600 px", "separadas", 1600),
)
EXTENSOES = r"(?:jpe?g|png|webp|bmp)"


def normalizar(valor):
    texto = unicodedata.normalize("NFD", str(valor or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^0-9A-Z]", "", texto.upper())


def achar_pares(pasta, so=None):
    """{nome: {"frente": Path, "verso": Path ou ausente, "esperado": Path ou ausente}} só dos que têm frente."""
    pares = {}
    for arquivo in sorted(Path(pasta).iterdir()):
        m = re.fullmatch(rf"(.+)_(frente|verso)\.{EXTENSOES}", arquivo.name, re.IGNORECASE)
        if m:
            pares.setdefault(m.group(1), {})[m.group(2).lower()] = arquivo
        elif arquivo.name.endswith("_esperado.json"):
            pares.setdefault(arquivo.name[: -len("_esperado.json")], {})["esperado"] = arquivo
    return {nome: p for nome, p in pares.items() if "frente" in p and (not so or nome in so)}


def achar_capturas(pasta, quantas):
    """As `quantas` últimas imagens que o serviço guardou em <pasta>/capturas/ (o nome começa pela data e hora)."""
    capturas = Path(pasta) / "capturas"
    if not capturas.is_dir():
        return []
    imagens = sorted(a for a in capturas.iterdir() if re.fullmatch(rf".+\.{EXTENSOES}", a.name, re.IGNORECASE))
    return imagens[-quantas:] if quantas > 0 else []


def como_o_totem_envia(img):
    """O totem manda o canvas como JPEG com qualidade 0,9: o artefato do JPEG também chega ao OCR."""
    ok, dados = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return cv2.imdecode(dados, cv2.IMREAD_COLOR) if ok else img


def _reducao(img, canvas):
    """Quanto a detecção encolhe a imagem (o EasyOCR limita o lado maior a `canvas`, com mag_ratio 1)."""
    return min(1.0, canvas / max(img.shape[:2]))


def ler(img, canvas):
    """(preparada, caixas, segundos de leitura): o mesmo caminho do serviço, com o canvas escolhido."""
    preparada = ocr_motor.preparar(img)
    inicio = time.perf_counter()
    caixas = ocr_motor._caixas_easyocr(preparada, canvas_size=canvas)
    return preparada, caixas, time.perf_counter() - inicio


def conferir(resultado, esperado):
    """Lista de (campo, lido, esperado, acertou) só dos campos que o gabarito traz, ou [] sem gabarito."""
    saida = []
    for campo in (c for c in CAMPOS if esperado and c in esperado):
        lido = (resultado["campos"].get(campo) or {}).get("valor")
        saida.append((campo, lido, esperado.get(campo), normalizar(lido) == normalizar(esperado.get(campo))))
    return saida


def descrever(resultado, conferencia):
    texto = []
    resposta = {campo: (esperado, acertou) for campo, _, esperado, acertou in conferencia}
    for campo in CAMPOS:
        info = resultado["campos"].get(campo) or {}
        extra = ""
        if campo == "cpf" and info.get("valor"):
            extra = ", digitos verificadores " + ("ok" if info.get("valido") else "NAO fecham")
        marca = ""
        if campo in resposta:
            esperado, acertou = resposta[campo]
            marca = "   [ok]" if acertou else f"   [ERRADO: esperado {esperado}]"
        texto.append(f"  {campo:16s}: {info.get('valor')!s:34s} ({info.get('origem')}{extra}){marca}")
    return texto


def secao_de_leitura(titulo, indice, total, tempo, imagens, caixas_por_imagem, linhas, resultado, conferencia):
    saida = [f"===== [{indice}/{total}] {titulo} =====",
             f"tempo de leitura: {tempo:.1f} s | " + " | ".join(imagens)]
    saida += descrever(resultado, conferencia)
    if conferencia:
        saida.append(f"  campos certos: {sum(ok for *_, ok in conferencia)} de {len(conferencia)}")
    saida.append(f"linhas que o OCR devolveu ({len(linhas)}):")
    saida += [f"  {n:03d}| {linha}" for n, linha in enumerate(linhas, 1)]
    for nome, caixas in caixas_por_imagem:
        saida.append(f"pedacos de texto ({nome}, {len(caixas)}): x = borda esquerda, y = centro, alt = altura, conf = confianca")
        for c in sorted(caixas, key=lambda c: (round(c["y"] / 8), c["x"])):
            saida.append(f"  x={c['x']:6.0f} y={c['y']:6.0f} alt={c['alt']:4.0f} conf={c.get('conf', 0):.2f} | {c['texto']}")
    saida.append("")
    return saida


def diagnosticar(nome, arquivos, avisar):
    """Lê um documento nas quatro configurações e devolve (linhas do relatório, resumo)."""
    pronta = bool(arquivos.get("pronta"))  # já está empilhada, como o totem enviou: não monta nem recomprime
    frente = ocr_motor.carregar_imagem(str(arquivos["frente"]))
    verso = ocr_motor.carregar_imagem(str(arquivos["verso"])) if "verso" in arquivos and not pronta else None
    esperado = None
    if "esperado" in arquivos:
        import json

        esperado = json.loads(arquivos["esperado"].read_text(encoding="utf-8"))
    empilhada = como_o_totem_envia(empilhar_como_o_totem(frente, verso)) if verso is not None else frente
    if pronta:
        descricao = f"imagem pronta (como o totem enviou) {frente.shape[1]}x{frente.shape[0]} px"
    else:
        descricao = (f"frente {frente.shape[1]}x{frente.shape[0]} px"
                     + (f", verso {verso.shape[1]}x{verso.shape[0]} px" if verso is not None else ", sem verso")
                     + f"; imagem que o totem envia: {empilhada.shape[1]}x{empilhada.shape[0]} px")
    relatorio = [f"##### Documento: {nome}", descricao, ""]
    resumo = []
    for indice, (titulo, modo, canvas) in enumerate(CONFIGURACOES, 1):
        if modo == "separadas" and verso is None:
            continue
        avisar(f"  [{indice}/{len(CONFIGURACOES)}] {titulo} ...")
        if modo == "empilhada":
            preparada, caixas, tempo = ler(empilhada, canvas)
            linhas = ocr_motor._montar_linhas(caixas)
            imagens = [f"imagem preparada {preparada.shape[1]}x{preparada.shape[0]}, "
                       f"a detecção encolhe para {_reducao(preparada, canvas):.0%}"]
            caixas_por_imagem = [("imagem empilhada", caixas)]
        else:
            prep_f, caixas_f, t_f = ler(frente, canvas)
            prep_v, caixas_v, t_v = ler(verso, canvas)
            linhas = ocr_motor._montar_linhas(caixas_f) + ocr_motor._montar_linhas(caixas_v)
            tempo = t_f + t_v
            imagens = [f"frente preparada {prep_f.shape[1]}x{prep_f.shape[0]} ({_reducao(prep_f, canvas):.0%})",
                       f"verso preparado {prep_v.shape[1]}x{prep_v.shape[0]} ({_reducao(prep_v, canvas):.0%})"]
            caixas_por_imagem = [("frente", caixas_f), ("verso", caixas_v)]
        resultado = extrator.extrair(linhas)
        conferencia = conferir(resultado, esperado)
        relatorio += secao_de_leitura(titulo, indice, len(CONFIGURACOES), tempo, imagens, caixas_por_imagem, linhas,
                                      resultado, conferencia)
        certos = sum(ok for *_, ok in conferencia) if conferencia else None
        resumo.append((nome, titulo, tempo, certos, len(conferencia), [c for c, _, _, ok in conferencia if not ok]))
        avisar(f"      {tempo:.0f} s" + (f", {certos} de {len(conferencia)} campos certos" if conferencia else ""))
    return relatorio, resumo


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pasta", default=str(AQUI / "amostras"), help="onde estão as fotos (padrão: amostras/)")
    ap.add_argument("--so", action="append", help="só este documento (o começo do nome do arquivo; pode repetir)")
    ap.add_argument("--imagem", action="append", help="uma imagem que já está pronta (empilhada como o totem envia); pode repetir")
    ap.add_argument("--capturas", nargs="?", const=1, type=int, metavar="N",
                    help="as N últimas imagens que o serviço guardou em amostras/capturas/ (padrão 1)")
    ap.add_argument("--como", metavar="DOCUMENTO",
                    help="com --imagem/--capturas: confere com amostras/<DOCUMENTO>_esperado.json (por exemplo meu_rg)")
    ap.add_argument("--saida", default=str(AQUI.parent / "medir-leitura.txt"), help="onde gravar o relatório")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    def avisar(texto):  # o console do Windows nem sempre mostra acento: no console vai sem acento, no relatório vai completo
        print(unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode(), flush=True)

    if args.imagem or args.capturas:
        imagens = [Path(i) for i in args.imagem or []] + (achar_capturas(args.pasta, args.capturas) if args.capturas else [])
        gabarito = Path(args.pasta) / f"{args.como}_esperado.json" if args.como else None
        if gabarito is not None and not gabarito.exists():
            avisar(f"Nao achei {gabarito}.")
            return 1
        pares = {}
        for imagem in imagens:
            proprio = imagem.with_name(imagem.stem + "_esperado.json")
            pares[imagem.stem] = {"frente": imagem, "pronta": True,
                                  **({"esperado": gabarito} if gabarito else {"esperado": proprio} if proprio.exists() else {})}
        if not pares:
            avisar(f"Nao achei imagens para ler (capturas em {Path(args.pasta) / 'capturas'}). "
                   "Ligue o scripts/depurar-ocr.bat, leia um documento no totem e tente de novo.")
            return 1
    else:
        pares = achar_pares(args.pasta, set(args.so) if args.so else None)
        if not pares:
            avisar(f"Nao achei fotos <nome>_frente.jpg e <nome>_verso.jpg em {args.pasta}.")
            return 1
    relatorio = ["Diagnostico da leitura do documento (fotos empilhadas como o totem faz).",
                 "Tem dados pessoais dos documentos lidos: nao publique e apague depois.", ""]
    resumo = []
    for numero, (nome, arquivos) in enumerate(sorted(pares.items()), 1):
        avisar(f"Documento {numero}/{len(pares)}: {nome}")
        linhas, parcial = diagnosticar(nome, arquivos, avisar)
        relatorio += linhas
        resumo += parcial
        Path(args.saida).write_text("\n".join(relatorio) + "\n", encoding="utf-8")  # já salva a cada documento
    relatorio += ["##### Resumo"]
    for nome, titulo, tempo, certos, total, errados in resumo:
        relatorio.append(f"{nome:14s} | {titulo[:62]:62s} | {tempo:5.1f} s | "
                         + (f"{certos}/{total} certos" + (f", errou: {', '.join(errados)}" if errados else "")
                            if certos is not None else "sem gabarito"))
    Path(args.saida).write_text("\n".join(relatorio) + "\n", encoding="utf-8")
    avisar("")
    avisar("Resumo:")
    for nome, titulo, tempo, certos, total, errados in resumo:
        avisar(f"  {nome}: {titulo[:48]} | {tempo:.0f} s | "
               + (f"{certos}/{total} certos" + (f", errou: {', '.join(errados)}" if errados else "")
                  if certos is not None else "sem gabarito"))
    avisar(f"Relatorio completo em {args.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
