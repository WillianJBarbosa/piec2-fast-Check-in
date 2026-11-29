"""Ajusta as margens de decisão (M19) a partir de pares de teste.

Usa o mesmo pares.csv da avaliar_pares.py (documento,selfie,esperado), que fica FORA do GitHub e
só pode ter fotos suas ou de pessoas que autorizaram. O script mede a razão (distância / limiar do
modelo) de cada par uma vez e depois testa várias margens, sem refazer a comparação.

    python calibrar_limites.py --pares pares.csv --modelo ArcFace
    python calibrar_limites.py --pares pares.csv --modelo ArcFace --salvar razoes.json   # guarda as razões
    python calibrar_limites.py --razoes razoes.json                                      # só refaz a varredura

Regra de escolha: nenhum falso aceite (aceitar a pessoa errada é o erro grave); entre as margens
assim, a que gera menos falsos rejeitos e, depois, menos pares para revisão. Com poucos pares o
resultado é só uma indicação: confira o aviso ao final.
"""
import argparse
import csv
import json
import sys


def classificar_razao(razao, margem_compativel, margem_diferente):
    if razao <= margem_compativel:
        return "compativel"
    if razao <= margem_diferente:
        return "revisar"
    return "diferente"


def avaliar_margens(pares, margem_compativel, margem_diferente):
    """pares: lista de (esperado, razao). Conta os erros para um par de margens."""
    r = {"acertos": 0, "revisar": 0, "falso_aceite": 0, "falso_rejeito": 0}
    for esperado, razao in pares:
        resultado = classificar_razao(razao, margem_compativel, margem_diferente)
        if resultado == "revisar":
            r["revisar"] += 1
        elif (esperado == "mesma") == (resultado == "compativel"):
            r["acertos"] += 1
        elif esperado == "diferente":  # resultado compatível para uma pessoa diferente
            r["falso_aceite"] += 1
        else:                          # resultado diferente para a mesma pessoa
            r["falso_rejeito"] += 1
    return r


def _passos(inicio, fim, passo=0.05):
    n = int(round((fim - inicio) / passo))
    return [round(inicio + i * passo, 2) for i in range(n + 1)]


def varrer(pares, compativeis=None, diferentes=None, teto_compativel=None):
    """Testa as combinações de margens e devolve (lista de resultados, melhor ou None).

    `teto_compativel` impede de afrouxar a margem de "compatível" além de um valor (usado quando há poucos pares).
    """
    compativeis = compativeis or _passos(0.50, 1.00)
    if teto_compativel is not None:
        compativeis = [c for c in compativeis if c <= teto_compativel]
    diferentes = diferentes or _passos(1.00, 1.60)
    resultados = []
    for c in compativeis:
        for d in diferentes:
            if d < c:
                continue
            resultados.append({"compativel": c, "diferente": d, **avaliar_margens(pares, c, d)})
    seguros = [x for x in resultados if x["falso_aceite"] == 0]
    if not seguros:
        return resultados, None
    # Menos falsos rejeitos, depois menos revisões; em empate, prefere a faixa de revisão mais larga
    # (mais conservadora: manda mais casos duvidosos para a recepção).
    melhor = min(seguros, key=lambda x: (x["falso_rejeito"], x["revisar"], -(x["diferente"] - x["compativel"])))
    return resultados, melhor


def avisos(pares):
    mesmas = sum(1 for e, _ in pares if e == "mesma")
    diferentes = len(pares) - mesmas
    texto = []
    if len(pares) < 30:
        texto.append(f"Só {len(pares)} pares: com menos de 30 a margem escolhida é uma indicação, não uma garantia.")
    if mesmas < 10 or diferentes < 10:
        texto.append(f"Pares 'mesma': {mesmas}, 'diferente': {diferentes}. Procure ter pelo menos 10 de cada.")
    return texto


def medir_razoes(arquivo_pares, modelo, detector):
    import comparar_rosto  # importa o DeepFace só aqui, para a varredura funcionar sem ele

    pares, ignorados = [], 0
    with open(arquivo_pares, newline="", encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            r = comparar_rosto.comparar(linha["documento"], linha["selfie"], modelo, detector)
            if "razao" in r:
                pares.append((linha["esperado"], r["razao"]))
            else:
                ignorados += 1  # sem rosto detectado: não serve para calibrar margens
    return pares, ignorados


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pares", default="pares.csv")
    ap.add_argument("--modelo", default="ArcFace")
    ap.add_argument("--detector", default="retinaface")
    ap.add_argument("--razoes", help="arquivo JSON de uma medição anterior (pula a comparação)")
    ap.add_argument("--salvar", help="grava as razões medidas neste arquivo JSON")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

    ignorados = 0
    if args.razoes:
        with open(args.razoes, encoding="utf-8") as f:
            pares = [(e, r) for e, r in json.load(f)]
    else:
        pares, ignorados = medir_razoes(args.pares, args.modelo, args.detector)
        if args.salvar:
            with open(args.salvar, "w", encoding="utf-8") as f:
                json.dump(pares, f)

    if not pares:
        print("Nenhum par com rosto detectado. Confira o pares.csv e as fotos.")
        return
    print(f"Pares usados: {len(pares)}" + (f" (ignorados por falta de rosto: {ignorados})" if ignorados else ""))
    mesmas = sorted(r for e, r in pares if e == "mesma")
    diferentes = sorted(r for e, r in pares if e == "diferente")
    if mesmas:
        print(f"Razões da MESMA pessoa:  de {mesmas[0]} a {mesmas[-1]}")
    if diferentes:
        print(f"Razões de pessoas DIFERENTES: de {diferentes[0]} a {diferentes[-1]}")
    if mesmas and diferentes and mesmas[-1] >= diferentes[0]:
        print("ATENÇÃO: as faixas se sobrepõem; nenhuma margem separa tudo. Parte dos casos tem de ir para revisão.")

    atual, _ = (avaliar_margens(pares, 0.85, 1.15), None)
    print(f"\nMargens atuais (0.85 / 1.15): {atual}")
    poucos = bool(avisos(pares))
    # Com poucos pares, só se aceita APERTAR a margem de "compatível" (mandar mais gente para revisão), nunca afrouxar.
    _, melhor = varrer(pares, teto_compativel=0.85 if poucos else None)
    if poucos:
        print("Como há poucos pares, a margem de 'compatível' não passa de 0.85 (só pode ficar mais rigorosa).")
    if melhor is None:
        print("Nenhuma combinação evita falso aceite com estes pares. Não afrouxe as margens; junte mais pares.")
    else:
        print(f"Melhor combinação sem falso aceite: {melhor}")
        print("\nPara usar, defina antes de subir o serviço facial:")
        print(f'    $env:FACIAL_MARGEM_COMPATIVEL = "{melhor["compativel"]}"')
        print(f'    $env:FACIAL_MARGEM_DIFERENTE = "{melhor["diferente"]}"')
    for aviso in avisos(pares):
        print("Aviso:", aviso)


if __name__ == "__main__":
    main()
