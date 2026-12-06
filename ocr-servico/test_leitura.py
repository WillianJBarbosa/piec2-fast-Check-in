"""Testes do núcleo do serviço (sem FastAPI). Usam só documentos fictícios.

Rode com:  python -m unittest -v test_leitura
Os testes que leem de verdade precisam do Tesseract com o idioma português.
"""
import io
import re
import threading
import time
import unicodedata
import unittest
from unittest import mock

from PIL import Image

import leitura  # primeiro: coloca ocr-prototipo no sys.path
import ocr_motor
import gerar_documentos_ficticios as gerador

TESSERACT = ocr_motor.disponivel("tesseract")


def normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto or ""))
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"[^A-Z0-9]", "", texto.upper())


def em_bytes(imagem, formato="PNG"):
    saida = io.BytesIO()
    imagem.save(saida, format=formato)
    return saida.getvalue()


class FormatoTest(unittest.TestCase):
    def test_reconhece_pelo_conteudo(self):
        branca = Image.new("RGB", (40, 40), "white")
        self.assertEqual(leitura.formato_da_imagem(em_bytes(branca, "PNG")), "png")
        self.assertEqual(leitura.formato_da_imagem(em_bytes(branca, "JPEG")), "jpeg")
        self.assertEqual(leitura.formato_da_imagem(em_bytes(branca, "BMP")), "bmp")
        self.assertEqual(leitura.formato_da_imagem(em_bytes(branca, "WEBP")), "webp")
        self.assertIsNone(leitura.formato_da_imagem(b"%PDF-1.7 ..."))
        self.assertIsNone(leitura.formato_da_imagem(b"<html>"))


class RecusasTest(unittest.TestCase):
    def erro(self, dados, motor="tesseract"):
        with self.assertRaises(leitura.ErroDeLeitura) as contexto:
            leitura.processar(dados, motor)
        return contexto.exception

    def test_motor_invalido(self):
        e = self.erro(b"x", motor="inventado")
        self.assertEqual((e.status, e.codigo), (400, "MOTOR_INVALIDO"))

    def test_imagem_vazia(self):
        e = self.erro(b"")
        self.assertEqual((e.status, e.codigo), (422, "IMAGEM_VAZIA"))

    def test_arquivo_que_nao_e_imagem(self):
        e = self.erro(b"%PDF-1.7 isto e um pdf")
        self.assertEqual((e.status, e.codigo), (415, "FORMATO_NAO_SUPORTADO"))

    def test_imagem_corrompida(self):
        e = self.erro(b"\x89PNG\r\n\x1a\n" + b"lixo" * 20)
        self.assertEqual((e.status, e.codigo), (422, "IMAGEM_ILEGIVEL"))
        self.assertIn("Envie a foto de novo", e.mensagem)

    def test_imagem_com_pixels_demais(self):
        dados = em_bytes(Image.new("RGB", (200, 100), "white"))
        with mock.patch.object(leitura, "MAX_PIXELS", 1000):
            e = self.erro(dados)
        self.assertEqual((e.status, e.codigo), (413, "IMAGEM_GRANDE_DEMAIS"))

    def test_motor_nao_instalado(self):
        dados = em_bytes(Image.new("RGB", (200, 100), "white"))
        with mock.patch.object(ocr_motor, "disponivel", return_value=False):
            e = self.erro(dados)
        self.assertEqual((e.status, e.codigo), (503, "MOTOR_INDISPONIVEL"))

    def test_falha_do_ocr_nao_vaza_a_mensagem_original(self):
        dados = em_bytes(Image.new("RGB", (200, 100), "white"))
        with mock.patch.object(ocr_motor, "disponivel", return_value=True), \
                mock.patch.object(ocr_motor, "ler_linhas_de_imagem", side_effect=RuntimeError("CPF 52998224725")):
            e = self.erro(dados)
        self.assertEqual((e.status, e.codigo), (500, "FALHA_NO_OCR"))
        self.assertNotIn("52998224725", e.mensagem)


@unittest.skipUnless(TESSERACT, "precisa do Tesseract com o idioma português")
class LeituraRealTest(unittest.TestCase):
    def test_imagem_sem_texto_pede_nova_foto(self):
        dados = em_bytes(Image.new("RGB", (1000, 640), (240, 240, 240)))
        with self.assertRaises(leitura.ErroDeLeitura) as contexto:
            leitura.processar(dados, "tesseract")
        self.assertEqual((contexto.exception.status, contexto.exception.codigo), (422, "TEXTO_NAO_ENCONTRADO"))
        self.assertIn("boa luz", contexto.exception.mensagem)

    def test_le_cnh_ficticia_em_png_e_em_foto_jpeg(self):
        pessoa = gerador.PESSOAS[1]
        limpo = gerador.cnh_nova(pessoa, None)
        esperado_nasc = "-".join(reversed(pessoa["nasc"].split("/")))
        for dados in (em_bytes(limpo, "PNG"), em_bytes(gerador.como_foto_de_celular(limpo, 1), "JPEG")):
            r = leitura.processar(dados, "tesseract")
            c = r["campos"]
            self.assertEqual(r["tipo_documento"], "CNH")
            self.assertEqual(normalizar(c["nome"]["valor"]), normalizar(pessoa["nome"]))
            self.assertEqual(c["cpf"]["valor"], pessoa["cpf"])
            self.assertEqual(c["data_nascimento"]["valor"], esperado_nasc)
            self.assertEqual(c["numero_documento"]["valor"], pessoa["registro"])
            self.assertEqual(r["motor"], "tesseract")
            self.assertEqual(r["corpo_guest"]["documentType"], "CNH")

    def test_resposta_nao_traz_o_texto_bruto_do_ocr(self):
        pessoa = gerador.PESSOAS[1]
        r = leitura.processar(em_bytes(gerador.cnh_nova(pessoa, None)), "tesseract")
        self.assertNotIn("linhas", r)
        self.assertNotIn(normalizar(pessoa["pai"]), normalizar(str(r)))
        self.assertNotIn(normalizar(pessoa["mae"]), normalizar(str(r)))


class DepuracaoTest(unittest.TestCase):
    """O arquivo com as linhas do OCR só existe quando a pessoa pede (DEPURAR.txt) e nunca derruba a leitura."""

    def test_sem_o_arquivo_depurar_nada_e_gravado(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as pasta, mock.patch.object(leitura, "_AMOSTRAS", Path(pasta)):
            leitura._guardar_linhas_para_depuracao(["NOME", "MARIA FICTICIA"])
            self.assertEqual(list(Path(pasta).iterdir()), [])

    def test_com_o_arquivo_depurar_grava_as_linhas_lidas(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as pasta, mock.patch.object(leitura, "_AMOSTRAS", Path(pasta)):
            (Path(pasta) / "DEPURAR.txt").write_text("")
            leitura._guardar_linhas_para_depuracao(["NOME", "MARIA FICTICIA"])
            self.assertEqual((Path(pasta) / "ultima-leitura.txt").read_text(encoding="utf-8"), "NOME\nMARIA FICTICIA\n")

    def test_pasta_inexistente_nao_derruba_a_leitura(self):
        from pathlib import Path
        with mock.patch.object(leitura, "_AMOSTRAS", Path("/pasta/que/nao/existe")):
            leitura._guardar_linhas_para_depuracao(["NOME"])  # não levanta erro


class CapturaParaDepuracaoTest(unittest.TestCase):
    """Com o DEPURAR.txt a imagem exata que chegou, os campos e as linhas ficam em amostras/capturas/ para repetir a leitura."""

    RESULTADO = {"campos": {"nome": {"valor": "MARIA FICTICIA", "origem": "rotulo"},
                            "cpf": {"valor": "11144477735", "origem": "rotulo"}}}

    def _com_depurar(self, pasta, ligado=True):
        from pathlib import Path
        if ligado:
            (Path(pasta) / "DEPURAR.txt").write_text("")
        return mock.patch.object(leitura, "_AMOSTRAS", Path(pasta))

    def test_sem_o_arquivo_depurar_nada_e_gravado(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as pasta, self._com_depurar(pasta, ligado=False):
            leitura._guardar_captura_para_depuracao(b"\xff\xd8\xff...", ["NOME"], self.RESULTADO, {})
            self.assertEqual(list(Path(pasta).iterdir()), [])

    def test_grava_imagem_campos_e_linhas_lado_a_lado(self):
        import tempfile
        from pathlib import Path
        imagem = b"\xff\xd8\xff" + b"x" * 2048
        with tempfile.TemporaryDirectory() as pasta, self._com_depurar(pasta):
            leitura._guardar_captura_para_depuracao(imagem, ["NOME", "MARIA FICTICIA"], self.RESULTADO,
                                                    {"preparo_ms": 1200, "leitura_ms": 18000})
            capturas = Path(pasta) / "capturas"
            jpgs, txts = sorted(capturas.glob("*.jpg")), sorted(capturas.glob("*.txt"))
            self.assertEqual((len(jpgs), len(txts)), (1, 1))
            self.assertEqual(jpgs[0].stem, txts[0].stem)
            self.assertEqual(jpgs[0].read_bytes(), imagem)
            texto = txts[0].read_text(encoding="utf-8")
            for esperado in ("nome            : MARIA FICTICIA", "(rotulo)", "11144477735", "001| NOME", "002| MARIA FICTICIA",
                             "preparo 1200 ms, leitura 18000 ms", "linhas (2):"):
                self.assertIn(esperado, texto)

    def test_guarda_so_as_ultimas(self):
        import tempfile
        from pathlib import Path
        nomes = [f"2026-01-01_00000{n}_000" for n in range(1, 6)]
        with tempfile.TemporaryDirectory() as pasta, self._com_depurar(pasta), \
                mock.patch.object(leitura, "_MANTER_CAPTURAS", 3), \
                mock.patch.object(leitura, "_nome_da_captura", side_effect=nomes):
            for _ in nomes:
                leitura._guardar_captura_para_depuracao(b"\x89PNG\r\n\x1a\n", ["NOME"], self.RESULTADO, {})
            restantes = sorted(p.name for p in (Path(pasta) / "capturas").iterdir())
            self.assertEqual(restantes, [f"{n}.{e}" for n in nomes[2:] for e in ("png", "txt")])

    def test_pasta_inexistente_ou_sem_permissao_nao_derruba_a_leitura(self):
        import tempfile
        from pathlib import Path
        with mock.patch.object(leitura, "_AMOSTRAS", Path("/pasta/que/nao/existe")):
            leitura._guardar_captura_para_depuracao(b"\xff\xd8\xff", ["NOME"], self.RESULTADO, {})
        with tempfile.TemporaryDirectory() as pasta, self._com_depurar(pasta), \
                mock.patch.object(Path, "mkdir", side_effect=PermissionError("sem permissao")):
            leitura._guardar_captura_para_depuracao(b"\xff\xd8\xff", ["NOME"], self.RESULTADO, {})  # não levanta erro

    def test_processar_grava_a_captura_quando_o_depurar_esta_ligado(self):
        import tempfile
        from pathlib import Path
        imagem = b"\xff\xd8\xff" + b"y" * 64
        linhas = ["NOME", "MARIA FICTICIA DA SILVA", "CPF 111.444.777-35"]
        with tempfile.TemporaryDirectory() as pasta, self._com_depurar(pasta), \
                mock.patch.object(leitura, "_conferir_tamanho_em_pixels"), \
                mock.patch.object(leitura.ocr_motor, "decodificar", return_value=mock.MagicMock(shape=(10, 10, 3))), \
                mock.patch.object(leitura.ocr_motor, "escolher_motor", return_value="easyocr"), \
                mock.patch.object(leitura.ocr_motor, "disponivel", return_value=True), \
                mock.patch.object(leitura.ocr_motor, "ler_linhas_de_imagem", return_value=(linhas, "easyocr")):
            leitura.processar(imagem)
            capturas = Path(pasta) / "capturas"
            self.assertEqual(len(list(capturas.glob("*.jpg"))), 1)
            self.assertIn("MARIA FICTICIA DA SILVA", next(capturas.glob("*.txt")).read_text(encoding="utf-8"))


class FilaTest(unittest.TestCase):
    """Quem chega com a vaga ocupada espera a vez em vez de ser recusado na hora."""

    def test_roda_na_hora_quando_ha_vaga(self):
        vagas = threading.BoundedSemaphore(1)
        self.assertEqual(leitura.executar_com_fila(vagas, 0, lambda a, b: a + b, 2, 3), 5)
        self.assertTrue(vagas.acquire(blocking=False))  # a vaga foi devolvida

    def test_espera_a_vaga_liberar(self):
        vagas = threading.BoundedSemaphore(1)
        vagas.acquire()
        threading.Timer(0.3, vagas.release).start()
        inicio = time.monotonic()
        self.assertEqual(leitura.executar_com_fila(vagas, 5, lambda: "ok"), "ok")
        self.assertGreaterEqual(time.monotonic() - inicio, 0.25)
        self.assertTrue(vagas.acquire(blocking=False))

    def test_recusa_com_429_depois_de_esperar_o_limite(self):
        vagas = threading.BoundedSemaphore(1)
        vagas.acquire()
        with self.assertRaises(leitura.ErroDeLeitura) as contexto:
            leitura.executar_com_fila(vagas, 0.2, lambda: "nunca")
        self.assertEqual((contexto.exception.status, contexto.exception.codigo), (429, "SERVICO_OCUPADO"))

    def test_devolve_a_vaga_quando_a_funcao_falha(self):
        vagas = threading.BoundedSemaphore(1)

        def falha():
            raise RuntimeError("x")

        for _ in range(3):
            with self.assertRaises(RuntimeError):
                leitura.executar_com_fila(vagas, 0, falha)
        self.assertTrue(vagas.acquire(blocking=False))


class AquecimentoTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, leitura, "_estado_do_aquecimento", "nao_iniciado")
        leitura._estado_do_aquecimento = "nao_iniciado"

    def test_aquece_o_motor_pedido(self):
        pedidos = []
        leitura.aquecer("easyocr", carregador=lambda motor: pedidos.append(motor) or motor)
        self.assertEqual(pedidos, ["easyocr"])
        self.assertEqual(leitura.estado_do_aquecimento(), "pronto")

    def test_falha_no_aquecimento_nao_derruba_o_servico(self):
        def quebra(_motor):
            raise OSError("sem rede")

        leitura.aquecer(carregador=quebra)  # não levanta
        self.assertEqual(leitura.estado_do_aquecimento(), "falhou")

    def test_em_segundo_plano_devolve_na_hora_e_termina_depois(self):
        liberar = threading.Event()
        inicio = time.monotonic()
        fio = leitura.aquecer_em_segundo_plano(carregador=lambda m: liberar.wait(5) or m)
        self.assertLess(time.monotonic() - inicio, 0.5)
        self.assertEqual(leitura.estado_do_aquecimento(), "em_andamento")
        liberar.set()
        fio.join(5)
        self.assertEqual(leitura.estado_do_aquecimento(), "pronto")


class TemposDaLeituraTest(unittest.TestCase):
    @unittest.skipUnless(TESSERACT, "precisa do Tesseract com o idioma português")
    def test_registra_o_tempo_de_cada_etapa_sem_dados_do_documento(self):
        pessoa = gerador.PESSOAS[1]
        dados = em_bytes(gerador.cnh_nova(pessoa, None))
        with self.assertLogs("ocr", level="INFO") as registro:
            leitura.processar(dados, "tesseract")
        linha = next(l for l in registro.output if "ocr etapas" in l)
        for chave in ("preparo_ms=", "leitura_ms=", "extracao_ms=", "largura=", "altura="):
            self.assertIn(chave, linha)
        for dado in (pessoa["nome"], pessoa["cpf"], pessoa["registro"], pessoa["nasc"]):
            self.assertNotIn(dado, linha)


if __name__ == "__main__":
    unittest.main()
