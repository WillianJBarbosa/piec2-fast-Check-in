"""Leituras REAIS do EasyOCR como rede de segurança contra regressões (dados pessoais trocados por fictícios).

`caixas_easyocr_anonimizadas.json` guarda os pedaços de texto (texto, posição, altura e confiança) que o EasyOCR devolveu
para fotos de dois RGs de Pernambuco, lidas em quatro configurações: a imagem empilhada como o totem a envia, com a
detecção de texto em 1600, 2000 e 2560 px, e frente e verso separados. Só os dados pessoais foram trocados (nome, CPF,
datas, número do RG, cidade, nomes dos pais e do diretor); o ruído da leitura é o original. Por isso cada correção nova do
extrator ou da montagem de linhas passa por saídas de OCR de verdade, e não só por frases que alguém imaginou.

Foi com estas leituras que apareceram três erros que os testes fictícios não pegavam: a borda do plástico lida como "1"
colava as linhas da data de nascimento e do documento de origem; a palavra CNH, que o RG imprime na lista de documentos
apresentados, fazia do RG uma CNH; e um pedaço de número ao lado do RG virava registro de CNH.

Para acrescentar uma leitura nova: rode scripts/diagnosticar-leitura.bat, troque os dados pessoais por fictícios (formato igual,
CPF válido) e inclua no JSON. Nunca ponha aqui uma leitura com dados de verdade.

Rode com:  python -m unittest -v test_leituras_reais
"""
import json
import random
import re
import unicodedata
import unittest
from datetime import date
from pathlib import Path

import extrator
import ocr_motor

DADOS = json.loads((Path(__file__).with_name("caixas_easyocr_anonimizadas.json")).read_text(encoding="utf-8"))
HOJE = date(2026, 12, 5)
CAMPOS = ("nome", "cpf", "data_nascimento", "numero_documento")


def normalizar(valor):
    texto = unicodedata.normalize("NFD", str(valor or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^0-9A-Z]", "", texto.upper())


def linhas_da_leitura(leitura, inclinacao=0.0, tremor=0.0, sorteio=None):
    """Monta as linhas como o serviço faz; opcionalmente inclina a foto (y cresce com x) e treme cada pedaço."""
    linhas = []
    for caixas in leitura["imagens"].values():
        pedacos = []
        for texto, x, y, alt, conf in caixas:
            deslocamento = inclinacao * x + (sorteio.uniform(-tremor, tremor) * alt if sorteio else 0.0)
            pedacos.append({"texto": texto, "x": x, "y": y + deslocamento, "alt": alt, "conf": conf})
        linhas += ocr_motor._montar_linhas(pedacos)
    return linhas


def extrair(leitura, **opcoes):
    return extrator.extrair(linhas_da_leitura(leitura, **opcoes), HOJE)


def leitura_de(documento, configuracao):
    return next(l for l in DADOS["leituras"] if l["documento"] == documento and l["configuracao"].startswith(configuracao))


class LeiturasReaisTest(unittest.TestCase):
    def test_o_arquivo_tem_os_dois_documentos_nas_quatro_configuracoes(self):
        self.assertEqual(len(DADOS["leituras"]), 8)
        self.assertEqual(sorted(DADOS["documentos"]), ["rg_a", "rg_b"])
        for documento in DADOS["documentos"]:
            self.assertEqual(sorted(l["configuracao"][0] for l in DADOS["leituras"] if l["documento"] == documento),
                             ["1", "2", "3", "4"])

    def test_cada_leitura_acerta_os_quatro_campos(self):
        for leitura in DADOS["leituras"]:
            esperado = DADOS["documentos"][leitura["documento"]]["esperado"]
            resultado = extrair(leitura)
            for campo in CAMPOS:
                with self.subTest(documento=leitura["documento"], configuracao=leitura["configuracao"], campo=campo):
                    self.assertEqual(normalizar(resultado["campos"][campo]["valor"]), normalizar(esperado[campo]))

    def test_data_de_nascimento_do_rg_b_na_deteccao_de_1600_px_vem_do_rotulo(self):
        # Antes, as linhas do rótulo, da data e do documento de origem viravam uma só, a data ficava com o rótulo CART.
        # e o nascimento sumia.
        resultado = extrair(leitura_de("rg_b", "1:"))
        self.assertEqual(resultado["campos"]["data_nascimento"], {"valor": "1999-03-22", "origem": "rotulo"})

    def test_a_palavra_cnh_do_verso_do_rg_nao_muda_o_tipo_do_documento(self):
        # Nas deteccoes de 2000 e 2560 px o OCR leu "Cnh" na lista de documentos apresentados e o RG virava CNH.
        for configuracao in ("2:", "3:"):
            with self.subTest(configuracao=configuracao):
                resultado = extrair(leitura_de("rg_a", configuracao))
                self.assertEqual(resultado["tipo_documento"], "RG")
                self.assertEqual(resultado["campos"]["numero_documento"]["valor"], "12.345.678")

    def test_numero_do_rg_nunca_vira_registro_de_cnh(self):
        for leitura in DADOS["leituras"]:
            with self.subTest(documento=leitura["documento"], configuracao=leitura["configuracao"]):
                self.assertNotEqual(extrair(leitura)["campos"]["numero_documento"].get("tipo_numero"), "REGISTRO_CNH")

    def test_valor_errado_nunca_sai_como_se_estivesse_certo(self):
        # Mesmo nas leituras piores (frente e verso separados), o que sair errado tem de ir para revisão.
        for leitura in DADOS["leituras"]:
            esperado = DADOS["documentos"][leitura["documento"]]["esperado"]
            resultado = extrair(leitura)
            for campo in CAMPOS:
                valor = resultado["campos"][campo]["valor"]
                if valor is not None and normalizar(valor) != normalizar(esperado[campo]):
                    self.assertTrue(resultado["precisa_revisao"], (leitura["configuracao"], campo, valor))

    def test_foto_levemente_torta_e_com_tremor_continua_certa(self):
        # Depois de endireitar sobra uma inclinação pequena. Sorteio fixo: o resultado é o mesmo a cada execução.
        sorteio = random.Random(5)
        certos = total = 0
        for _ in range(12):
            inclinacao = sorteio.uniform(-0.02, 0.02)
            for leitura in DADOS["leituras"]:
                esperado = DADOS["documentos"][leitura["documento"]]["esperado"]
                resultado = extrair(leitura, inclinacao=inclinacao, tremor=0.15, sorteio=sorteio)
                for campo in CAMPOS:
                    total += 1
                    certos += normalizar(resultado["campos"][campo]["valor"]) == normalizar(esperado[campo])
        self.assertGreaterEqual(certos / total, 0.97, f"{certos} de {total}")


if __name__ == "__main__":
    unittest.main()
