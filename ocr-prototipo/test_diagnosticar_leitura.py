"""Testes do diagnosticar_leitura.py com um leitor falso no lugar do EasyOCR (não precisam de EasyOCR nem de Tesseract).

Rode com:  python -m unittest -v test_diagnosticar_leitura
"""
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import cv2
import numpy as np

import diagnosticar_leitura as diag
import ocr_motor

# Frente e verso de um documento FICTÍCIO, como o EasyOCR devolveria: (texto, x, y, altura).
LINHAS_DO_DOCUMENTO = [("NOME", 60, 100, 14), ("<< MARCOS ANTONIO DA SILVA SANTOS >>", 60, 140, 28),
                       ("REGISTRO GERAL 12.345.678", 60, 200, 24), ("CPF 111.444.777-35", 60, 260, 24),
                       ("DATA DE NASCIMENTO", 400, 300, 14), ("17/08/2005", 400, 340, 30)]


class LeitorFalso:
    def __init__(self):
        self.chamadas = []

    def readtext(self, img, **opcoes):
        self.chamadas.append(opcoes)
        return [([[x, y - alt / 2], [x + 300, y - alt / 2], [x + 300, y + alt / 2], [x, y + alt / 2]], texto, 0.9)
                for texto, x, y, alt in LINHAS_DO_DOCUMENTO]


def grava_foto(pasta, nome):
    img = np.full((480, 640, 3), 235, dtype=np.uint8)
    cv2.putText(img, "DOCUMENTO", (40, 200), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (20, 20, 20), 4)
    assert cv2.imwrite(str(Path(pasta) / nome), img)


class AcharParesTest(unittest.TestCase):
    def test_acha_frente_verso_e_gabarito_pelo_nome(self):
        with tempfile.TemporaryDirectory() as pasta:
            for nome in ("ana_frente.jpg", "ana_verso.png", "ana_esperado.json", "bia_frente.png", "so_verso.jpg", "ruido.txt"):
                (Path(pasta) / nome).write_bytes(b"x")
            pares = diag.achar_pares(pasta)
            self.assertEqual(sorted(pares), ["ana", "bia"])  # "so_verso" não tem frente
            self.assertEqual(sorted(pares["ana"]), ["esperado", "frente", "verso"])
            self.assertEqual(sorted(pares["bia"]), ["frente"])
            self.assertEqual(sorted(diag.achar_pares(pasta, {"bia"})), ["bia"])


class AcharCapturasTest(unittest.TestCase):
    def test_devolve_as_ultimas_em_ordem_e_ignora_o_que_nao_e_imagem(self):
        with tempfile.TemporaryDirectory() as pasta:
            capturas = Path(pasta) / "capturas"
            capturas.mkdir()
            for nome in ("2026-01-01_000003_000.jpg", "2026-01-01_000001_000.png", "2026-01-01_000002_000.jpg",
                         "2026-01-01_000002_000.txt", "2026-01-01_000002_000_esperado.json"):
                (capturas / nome).write_bytes(b"x")
            ultimas = [a.name for a in diag.achar_capturas(pasta, 2)]
            self.assertEqual(ultimas, ["2026-01-01_000002_000.jpg", "2026-01-01_000003_000.jpg"])
            self.assertEqual(len(diag.achar_capturas(pasta, 10)), 3)
            self.assertEqual(diag.achar_capturas(pasta, 0), [])

    def test_sem_a_pasta_devolve_vazio(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.assertEqual(diag.achar_capturas(pasta, 3), [])


class DiagnosticoTest(unittest.TestCase):
    def setUp(self):
        self.leitor = LeitorFalso()
        patcher = mock.patch.object(ocr_motor, "_leitor_easyocr", self.leitor)
        patcher.start()
        self.addCleanup(patcher.stop)
        # O preparo de verdade (ampliar para 1800 px, tirar ruído) é lento e não é o que se testa aqui.
        preparo = mock.patch.object(ocr_motor, "preparar", lambda img, **_: cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
        preparo.start()
        self.addCleanup(preparo.stop)
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        grava_foto(self.pasta.name, "doc_frente.png")
        grava_foto(self.pasta.name, "doc_verso.png")
        self.saida = Path(self.pasta.name) / "relatorio.txt"

    def rodar(self, esperado=None, *argumentos, codigo_esperado=0):
        if esperado is not None:
            (Path(self.pasta.name) / "doc_esperado.json").write_text(json.dumps(esperado), encoding="utf-8")
        with mock.patch("sys.stdout", new=types.SimpleNamespace(write=lambda *_: None, flush=lambda: None,
                                                                reconfigure=lambda **_: None)):
            codigo = diag.main(["--pasta", self.pasta.name, "--saida", str(self.saida), *argumentos])
        self.assertEqual(codigo, codigo_esperado)
        return self.saida.read_text(encoding="utf-8") if self.saida.exists() else ""

    def guardar_capturas(self, *nomes):
        capturas = Path(self.pasta.name) / "capturas"
        capturas.mkdir(exist_ok=True)
        for nome in nomes:
            grava_foto(capturas, nome)
            (capturas / (Path(nome).stem + ".txt")).write_text("relatorio do servico")
        return capturas

    def test_le_nas_quatro_configuracoes_com_o_canvas_de_cada_uma(self):
        texto = self.rodar()
        canvas = [c.get("canvas_size") for c in self.leitor.chamadas]
        self.assertEqual(canvas, [1600, 2000, 2560, 1600, 1600])  # as 3 empilhadas e as 2 metades
        for titulo, _, _ in diag.CONFIGURACOES:
            self.assertIn(titulo, texto)
        self.assertIn("##### Documento: doc", texto)
        self.assertIn("##### Resumo", texto)

    def test_relatorio_traz_campos_linhas_e_pedacos_de_texto(self):
        texto = self.rodar()
        self.assertIn("MARCOS ANTONIO DA SILVA SANTOS", texto)
        self.assertIn("11144477735", texto)
        self.assertIn("linhas que o OCR devolveu", texto)
        self.assertIn("pedacos de texto (imagem empilhada", texto)
        self.assertIn("conf=0.90", texto)

    def test_com_gabarito_diz_o_que_acertou_e_o_que_errou(self):
        texto = self.rodar({"nome": "Marcos Antonio da Silva Santos", "cpf": "11144477735", "data_nascimento": "2005-08-17",
                            "numero_documento": "12345678"})
        self.assertIn("campos certos: 4 de 4", texto)
        texto = self.rodar({"nome": "Marcos Antonio da Silva Santos", "cpf": "99999999999", "data_nascimento": "2005-08-17",
                            "numero_documento": "12345678"})
        self.assertIn("[ERRADO: esperado 99999999999]", texto)
        self.assertIn("campos certos: 3 de 4", texto)
        self.assertIn("errou: cpf", texto)

    def test_sem_verso_le_so_a_frente_sem_a_configuracao_das_metades(self):
        (Path(self.pasta.name) / "doc_verso.png").unlink()
        texto = self.rodar()
        self.assertNotIn("frente e verso separados", texto)
        self.assertEqual([c.get("canvas_size") for c in self.leitor.chamadas], [1600, 2000, 2560])

    def test_capturas_le_so_a_mais_recente_e_so_empilhada(self):
        self.guardar_capturas("2026-01-01_000001_000.jpg", "2026-01-01_000002_000.jpg")
        texto = self.rodar(None, "--capturas")
        self.assertIn("##### Documento: 2026-01-01_000002_000", texto)
        self.assertNotIn("2026-01-01_000001_000", texto)
        self.assertIn("imagem pronta (como o totem enviou)", texto)
        self.assertNotIn("frente e verso separados", texto)
        self.assertEqual([c.get("canvas_size") for c in self.leitor.chamadas], [1600, 2000, 2560])

    def test_capturas_com_numero_le_as_ultimas_n(self):
        self.guardar_capturas("2026-01-01_000001_000.jpg", "2026-01-01_000002_000.jpg", "2026-01-01_000003_000.jpg")
        texto = self.rodar(None, "--capturas", "2")
        self.assertNotIn("2026-01-01_000001_000", texto)
        self.assertIn("2026-01-01_000002_000", texto)
        self.assertIn("2026-01-01_000003_000", texto)

    def test_como_confere_a_captura_com_o_gabarito_do_documento(self):
        self.guardar_capturas("2026-01-01_000001_000.jpg")
        esperado = {"nome": "Marcos Antonio da Silva Santos", "cpf": "11144477735", "data_nascimento": "2005-08-17",
                    "numero_documento": "12345678"}
        texto = self.rodar(esperado, "--capturas", "--como", "doc")
        self.assertIn("campos certos: 4 de 4", texto)
        esperado["cpf"] = "99999999999"
        texto = self.rodar(esperado, "--capturas", "--como", "doc")
        self.assertIn("errou: cpf", texto)

    def test_como_que_nao_existe_avisa_e_sai_com_erro(self):
        self.guardar_capturas("2026-01-01_000001_000.jpg")
        self.rodar(None, "--capturas", "--como", "ninguem", codigo_esperado=1)

    def test_imagem_pelo_caminho_usa_o_gabarito_ao_lado_dela(self):
        capturas = self.guardar_capturas("minha.png")
        (capturas / "minha_esperado.json").write_text(json.dumps({"cpf": "11144477735"}), encoding="utf-8")
        texto = self.rodar(None, "--imagem", str(capturas / "minha.png"))
        self.assertIn("##### Documento: minha", texto)
        self.assertIn("campos certos: 1 de 1", texto)

    def test_capturas_sem_nenhuma_avisa_e_sai_com_erro(self):
        self.rodar(None, "--capturas", codigo_esperado=1)

    def test_sem_fotos_avisa_e_sai_com_erro(self):
        with tempfile.TemporaryDirectory() as vazia:
            with mock.patch("sys.stdout", new=types.SimpleNamespace(write=lambda *_: None, flush=lambda: None,
                                                                    reconfigure=lambda **_: None)):
                self.assertEqual(diag.main(["--pasta", vazia, "--saida", str(Path(vazia) / "x.txt")]), 1)


if __name__ == "__main__":
    unittest.main()
