"""Testes do pré-processamento de imagem (não precisam de Tesseract nem de EasyOCR).

Rode com:  python -m unittest -v
"""
import io
import os
import sys
import threading
import time
import types
import unittest
from unittest import mock

import cv2
import numpy as np
from PIL import Image

import ocr_motor


def imagem_com_linhas_de_texto(largura=1000, altura=640):
    """Imagem clara com várias linhas de texto horizontais, para testar a inclinação."""
    img = np.full((altura, largura, 3), 245, dtype=np.uint8)
    for i in range(8):
        y = 70 + i * 65
        cv2.putText(img, "NOME DE TESTE DA PESSOA FICTICIA", (40, y), cv2.FONT_HERSHEY_SIMPLEX, 1.3,
                    (20, 20, 20), 3, cv2.LINE_AA)
    return img


def girar(img, graus):
    h, w = img.shape[:2]
    matriz = cv2.getRotationMatrix2D((w / 2, h / 2), graus, 1.0)
    return cv2.warpAffine(img, matriz, (w, h), borderMode=cv2.BORDER_CONSTANT, borderValue=(245, 245, 245))


def como_png(img_bgr):
    saida = io.BytesIO()
    Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)).save(saida, format="PNG")
    return saida.getvalue()


class DecodificarTest(unittest.TestCase):
    def test_abre_imagem_em_memoria(self):
        img = ocr_motor.decodificar(como_png(imagem_com_linhas_de_texto(300, 200)))
        self.assertEqual(img.shape, (200, 300, 3))

    def test_recusa_bytes_vazios_e_arquivo_que_nao_e_imagem(self):
        with self.assertRaises(ValueError):
            ocr_motor.decodificar(b"")
        with self.assertRaises(ValueError):
            ocr_motor.decodificar(b"isto nao e uma imagem")


class InclinacaoTest(unittest.TestCase):
    def test_detecta_inclinacao_e_endireita(self):
        torta = girar(imagem_com_linhas_de_texto(), 7.0)
        angulo = ocr_motor._angulo_do_texto(cv2.cvtColor(torta, cv2.COLOR_BGR2GRAY))
        self.assertGreater(abs(angulo), 5.0)
        reta = ocr_motor.endireitar(torta)
        sobra = ocr_motor._angulo_do_texto(cv2.cvtColor(reta, cv2.COLOR_BGR2GRAY))
        self.assertLess(abs(sobra), 1.5)

    def test_nao_mexe_em_imagem_que_ja_esta_reta(self):
        reta = imagem_com_linhas_de_texto()
        self.assertEqual(ocr_motor._angulo_do_texto(cv2.cvtColor(reta, cv2.COLOR_BGR2GRAY)), 0.0)
        self.assertIs(ocr_motor.endireitar(reta), reta)


class PrepararTest(unittest.TestCase):
    def test_devolve_imagem_em_cinza(self):
        pronta = ocr_motor.preparar(imagem_com_linhas_de_texto())
        self.assertEqual(pronta.ndim, 2)
        self.assertEqual(pronta.dtype, np.uint8)

    def test_reduz_foto_grande_demais(self):
        grande = np.full((1500, 4800, 3), 240, dtype=np.uint8)
        pronta = ocr_motor.preparar(grande)
        self.assertLessEqual(pronta.shape[1], 3200)

    def test_amplia_imagem_pequena(self):
        pequena = imagem_com_linhas_de_texto(900, 560)
        pronta = ocr_motor.preparar(pequena)
        self.assertGreaterEqual(pronta.shape[1], 1800)


class TesseractTest(unittest.TestCase):
    def test_disponivel_respeita_tesseract_cmd(self):
        """Com o Tesseract fora do PATH, TESSERACT_CMD precisa valer também na checagem."""
        import pytesseract

        anterior = pytesseract.pytesseract.tesseract_cmd
        self.addCleanup(setattr, pytesseract.pytesseract, "tesseract_cmd", anterior)
        falso = os.path.join("pasta", "que", "nao", "existe", "tesseract.exe")
        with mock.patch.dict(os.environ, {"TESSERACT_CMD": falso}):
            self.assertFalse(ocr_motor.disponivel("tesseract"))
            self.assertEqual(pytesseract.pytesseract.tesseract_cmd, falso)


class LeitorEasyocrTest(unittest.TestCase):
    """O leitor do EasyOCR demora a carregar: carrega uma vez só e o aquecimento já deixa tudo pronto."""

    def setUp(self):
        self.criados = []
        criados = self.criados

        class Leitor:
            def __init__(self, idiomas, gpu=False, verbose=False):
                time.sleep(0.2)  # carregar o modelo demora
                criados.append(idiomas)

            def readtext(self, img, **opcoes):
                self.ultima = img
                self.opcoes = opcoes
                return [([[0, 0], [10, 0], [10, 10], [0, 10]], "FAST", 0.9)]

        falso = types.ModuleType("easyocr")
        falso.Reader = Leitor
        patcher = mock.patch.dict(sys.modules, {"easyocr": falso})
        patcher.start()
        self.addCleanup(patcher.stop)
        anterior = ocr_motor._leitor_easyocr
        ocr_motor._leitor_easyocr = None
        self.addCleanup(setattr, ocr_motor, "_leitor_easyocr", anterior)

    def test_leituras_ao_mesmo_tempo_carregam_o_modelo_uma_vez_so(self):
        fios = [threading.Thread(target=ocr_motor._leitor) for _ in range(6)]
        for f in fios:
            f.start()
        for f in fios:
            f.join()
        self.assertEqual(self.criados, [["pt"]])

    def test_aquecer_carrega_o_leitor_e_le_uma_frase_de_mentira(self):
        with mock.patch.object(ocr_motor, "escolher_motor", return_value="easyocr"):
            self.assertEqual(ocr_motor.aquecer("auto"), "easyocr")
        self.assertEqual(self.criados, [["pt"]])
        img = ocr_motor._leitor_easyocr.ultima
        self.assertEqual(img.ndim, 2)
        self.assertLess(int(img.min()), 50)  # tem tinta escura: a leitura de mentira usa o reconhecimento de texto

    def test_opcoes_extras_chegam_ao_readtext(self):
        img = np.full((20, 20), 255, dtype=np.uint8)
        ocr_motor._linhas_easyocr(img)
        self.assertEqual(ocr_motor._leitor_easyocr.opcoes, {})
        ocr_motor._linhas_easyocr(img, canvas_size=1600)
        self.assertEqual(ocr_motor._leitor_easyocr.opcoes, {"canvas_size": 1600})

    def test_ocr_canvas_size_vem_do_ambiente_e_o_argumento_vale_mais(self):
        img = np.full((20, 20), 255, dtype=np.uint8)
        with mock.patch.dict(os.environ, {"OCR_CANVAS_SIZE": "1600"}):
            ocr_motor._linhas_easyocr(img)
            self.assertEqual(ocr_motor._leitor_easyocr.opcoes, {"canvas_size": 1600})
            ocr_motor._linhas_easyocr(img, canvas_size=1280)
            self.assertEqual(ocr_motor._leitor_easyocr.opcoes, {"canvas_size": 1280})

    def test_ocr_canvas_size_invalido_ou_pequeno_demais_e_ignorado(self):
        img = np.full((20, 20), 255, dtype=np.uint8)
        for valor in ("", "abc", "100", "-5", "1,6"):
            with mock.patch.dict(os.environ, {"OCR_CANVAS_SIZE": valor}):
                ocr_motor._linhas_easyocr(img)
                self.assertEqual(ocr_motor._leitor_easyocr.opcoes, {}, valor)

    def test_aquecer_com_tesseract_nao_carrega_o_easyocr(self):
        with mock.patch.object(ocr_motor, "escolher_motor", return_value="tesseract"):
            self.assertEqual(ocr_motor.aquecer("auto"), "tesseract")
        self.assertEqual(self.criados, [])

    def test_depois_do_aquecimento_a_leitura_nao_carrega_de_novo(self):
        with mock.patch.object(ocr_motor, "escolher_motor", return_value="easyocr"):
            ocr_motor.aquecer("auto")
            ocr_motor.ler_linhas_de_imagem(imagem_com_linhas_de_texto(), "easyocr")
        self.assertEqual(len(self.criados), 1)


class MontarLinhasTest(unittest.TestCase):
    """Como os pedaços de texto do EasyOCR viram linhas. Alturas e posições fictícias, na proporção do RG de
    Pernambuco: o rótulo NOME é pequeno, fica na mesma linha do nome e o OCR lê esse rótulo como lixo."""

    @staticmethod
    def caixa(texto, x, y, alt):
        return {"texto": texto, "x": x, "y": y, "alt": alt}

    def test_rotulo_pequeno_ao_lado_do_nome_vai_para_uma_linha_de_cima(self):
        caixas = [self.caixa("ESTADO DE PERNAMBUCO", 240, 140, 24),
                  self.caixa("MOMG", 220, 236, 14), self.caixa("Willian Jaime da Silva Barbosa", 285, 233, 26),
                  self.caixa("FILIACAO", 350, 270, 12)]
        self.assertEqual(ocr_motor._montar_linhas(caixas),
                         ["ESTADO DE PERNAMBUCO", "MOMG", "Willian Jaime da Silva Barbosa", "FILIACAO"])

    def test_pedacos_do_mesmo_tamanho_continuam_na_mesma_linha(self):
        caixas = [self.caixa("NOME", 100, 50, 20), self.caixa("MARCOS ANTONIO DA SILVA", 180, 51, 21)]
        self.assertEqual(ocr_motor._montar_linhas(caixas), ["NOME MARCOS ANTONIO DA SILVA"])

    def test_rotulo_comprido_ou_valor_curto_ou_com_numero_nao_se_separam(self):
        for rotulo, valor in [("NATURALIDADE", "Surubim - PE"), ("CPF", "143.923.074-92"),
                              ("RG", "Maria Jose da Silva 2020"), ("NASCIMENTO", "Maria Jose da Silva")]:
            with self.subTest(rotulo=rotulo, valor=valor):
                caixas = [self.caixa(rotulo, 100, 50, 12), self.caixa(valor, 200, 50, 24)]
                self.assertEqual(ocr_motor._montar_linhas(caixas), [f"{rotulo} {valor}"])

    def test_rotulo_pequeno_ao_lado_de_um_nome_curto_tambem_se_separa(self):
        caixas = [self.caixa("UNV", 100, 50, 12), self.caixa("Maria da Silva", 200, 50, 24)]
        self.assertEqual(ocr_motor._montar_linhas(caixas), ["UNV", "Maria da Silva"])

    def test_ordem_das_linhas_e_das_colunas(self):
        caixas = [self.caixa("direita", 300, 100, 20), self.caixa("esquerda", 50, 101, 20),
                  self.caixa("embaixo", 50, 200, 20)]
        self.assertEqual(ocr_motor._montar_linhas(caixas), ["esquerda direita", "embaixo"])

    def test_sem_pedacos_nao_ha_linhas(self):
        self.assertEqual(ocr_motor._montar_linhas([]), [])

    def test_pedaco_alto_e_solto_nao_cola_duas_linhas_vizinhas(self):
        # Alturas e posições na proporção de um RG de Pernambuco lido pelo EasyOCR: a borda do plástico foi lida como "1",
        # alto como duas linhas, e juntava o rótulo da data, a data e a linha do documento de origem numa só.
        caixas = [self.caixa("NATURALIDADE", 229, 2070, 36), self.caixa("DATA DE NASCIMENTO", 1191, 2060, 36),
                  self.caixa("GARANHUNS", 250, 2138, 65), self.caixa("22/03/1999", 1169, 2115, 84),
                  self.caixa("1", 1614, 2148, 90),
                  self.caixa("DOC ORIGEM", 229, 2202, 36), self.caixa("<<", 476, 2210, 40),
                  self.caixa("CN 12.345 LA34 CART.", 562, 2205, 68),
                  self.caixa("CAMARAGIBE-PE", 247, 2271, 66)]
        linhas = ocr_motor._montar_linhas(caixas)
        self.assertEqual(linhas, ["NATURALIDADE DATA DE NASCIMENTO", "GARANHUNS 22/03/1999 1",
                                  "DOC ORIGEM << CN 12.345 LA34 CART.", "CAMARAGIBE-PE"])

    def test_rotulo_pequeno_alinhado_embaixo_do_valor_grande_fica_na_mesma_linha(self):
        caixas = [self.caixa("CPF", 100, 128, 20), self.caixa("111.444.777-35", 180, 100, 60)]
        self.assertEqual(ocr_motor._montar_linhas(caixas), ["CPF 111.444.777-35"])

    def test_documento_levemente_torto_continua_com_as_linhas_inteiras(self):
        # Depois de endireitar sobra uma inclinação pequena: a ponta direita da linha fica um pouco abaixo da esquerda.
        inclinacao = 0.015
        caixas = [self.caixa(f"L{linha}C{coluna}", x, 100 + 70 * linha + inclinacao * x, 40)
                  for linha in range(5) for coluna, x in enumerate((100, 500, 900, 1300))]
        linhas = ocr_motor._montar_linhas(caixas)
        self.assertEqual(linhas, [" ".join(f"L{linha}C{coluna}" for coluna in range(4)) for linha in range(5)])

    def test_linhas_vizinhas_sem_sobreposicao_ficam_separadas(self):
        caixas = [self.caixa("em cima", 100, 100, 40), self.caixa("embaixo", 100, 145, 40)]
        self.assertEqual(ocr_motor._montar_linhas(caixas), ["em cima", "embaixo"])


class TemposDoPreparoTest(unittest.TestCase):
    def test_devolve_o_tempo_do_preparo_e_da_leitura(self):
        tempos = {}
        with mock.patch.object(ocr_motor, "_linhas_easyocr", return_value=["LINHA"]):
            linhas, motor = ocr_motor.ler_linhas_de_imagem(imagem_com_linhas_de_texto(), "easyocr", tempos)
        self.assertEqual((linhas, motor), (["LINHA"], "easyocr"))
        self.assertEqual(set(tempos), {"preparo_ms", "leitura_ms"})
        self.assertTrue(all(isinstance(v, int) and v >= 0 for v in tempos.values()))

    def test_sem_o_argumento_continua_funcionando(self):
        with mock.patch.object(ocr_motor, "_linhas_easyocr", return_value=["LINHA"]):
            self.assertEqual(ocr_motor.ler_linhas_de_imagem(imagem_com_linhas_de_texto(), "easyocr")[0], ["LINHA"])


if __name__ == "__main__":
    unittest.main()
