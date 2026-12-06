"""Testes do núcleo do serviço facial, sem FastAPI e sem DeepFace. Usam imagens sintéticas (quadrados coloridos).

Rode com:  python -m unittest -v test_verificacao
"""
import base64
import io
import threading
import time
import unittest

from PIL import Image

import verificacao  # coloca facial-prototipo no caminho de import
import comparar_rosto  # noqa: E402
from verificacao import ErroDeVerificacao

LIMITE = 1024 * 1024


def imagem_b64(formato="PNG", tamanho=(40, 40), cor=(120, 80, 60)):
    saida = io.BytesIO()
    Image.new("RGB", tamanho, cor).save(saida, format=formato)
    return base64.b64encode(saida.getvalue()).decode()


def corpo():
    return {"documento": imagem_b64(), "selfie": imagem_b64("JPEG")}


def comparador_fixo(resultado, **extra):
    def comparar(documento, selfie, modelo=None, detector=None):
        assert isinstance(documento, bytes) and isinstance(selfie, bytes)
        return {"modelo": modelo, "detector": detector, "metrica": "cosine", "resultado": resultado, **extra}

    return comparar


class DecodificacaoTest(unittest.TestCase):
    def erro(self, campo, valor, limite=LIMITE):
        with self.assertRaises(ErroDeVerificacao) as contexto:
            verificacao.decodificar_imagem(campo, valor, limite)
        return contexto.exception

    def test_decodifica_imagem_valida(self):
        dados = verificacao.decodificar_imagem("selfie", imagem_b64(), LIMITE)
        self.assertEqual(verificacao.formato_da_imagem(dados), "png")

    def test_campo_ausente_ou_vazio(self):
        for valor in (None, "", "   ", 123):
            e = self.erro("selfie", valor)
            self.assertEqual((e.status, e.codigo), (422, "IMAGEM_VAZIA"))

    def test_base64_invalido(self):
        e = self.erro("documento", "isto não é base64!!")
        self.assertEqual((e.status, e.codigo), (422, "IMAGEM_INVALIDA"))
        self.assertIn("documento", e.mensagem)

    def test_formato_que_nao_e_imagem(self):
        e = self.erro("selfie", base64.b64encode(b"%PDF-1.4 nao e imagem").decode())
        self.assertEqual((e.status, e.codigo), (415, "FORMATO_NAO_SUPORTADO"))

    def test_imagem_corrompida(self):
        e = self.erro("selfie", base64.b64encode(b"\x89PNG\r\n\x1a\nlixo").decode())
        self.assertEqual((e.status, e.codigo), (422, "IMAGEM_ILEGIVEL"))

    def test_imagem_maior_que_o_limite(self):
        e = self.erro("selfie", imagem_b64(tamanho=(200, 200)), limite=100)
        self.assertEqual((e.status, e.codigo), (413, "IMAGEM_GRANDE_DEMAIS"))

    def test_imagem_com_pixels_demais(self):
        antigo = verificacao.MAX_PIXELS
        verificacao.MAX_PIXELS = 100
        self.addCleanup(setattr, verificacao, "MAX_PIXELS", antigo)
        e = self.erro("selfie", imagem_b64(tamanho=(40, 40)))
        self.assertEqual((e.status, e.codigo), (413, "IMAGEM_GRANDE_DEMAIS"))

    def test_mensagens_de_erro_nao_trazem_o_conteudo_enviado(self):
        segredo = "SEGREDO-DO-HOSPEDE"
        e = self.erro("selfie", base64.b64encode(segredo.encode()).decode())
        self.assertNotIn(segredo, e.mensagem)


class VerificarTest(unittest.TestCase):
    def test_compativel_nao_precisa_de_revisao(self):
        r = verificacao.verificar(corpo(), LIMITE, comparador=comparador_fixo("compativel", razao=0.5))
        self.assertEqual(r["resultado"], "compativel")
        self.assertFalse(r["precisa_revisao"])
        self.assertEqual(r["razao"], 0.5)
        self.assertEqual(r["modelo"], verificacao.MODELO)

    def test_revisar_e_diferente_precisam_de_revisao(self):
        for resultado in ("revisar", "diferente"):
            r = verificacao.verificar(corpo(), LIMITE, comparador=comparador_fixo(resultado, razao=1.3))
            self.assertTrue(r["precisa_revisao"], resultado)

    def test_sem_rosto_vai_para_revisao_com_motivo(self):
        r = verificacao.verificar(corpo(), LIMITE,
                                  comparador=comparador_fixo("revisar", motivo="rosto não detectado em selfie"))
        self.assertEqual(r["resultado"], "revisar")
        self.assertIn("selfie", r["motivo"])
        self.assertNotIn("razao", r)

    def test_a_resposta_nao_devolve_as_imagens(self):
        r = verificacao.verificar(corpo(), LIMITE, comparador=comparador_fixo("compativel", razao=0.4))
        self.assertEqual(set(r), {"resultado", "precisa_revisao", "modelo", "razao"})

    def test_modelo_e_detector_configuraveis(self):
        r = verificacao.verificar(corpo(), LIMITE, modelo="Facenet512", detector="opencv",
                                  comparador=comparador_fixo("compativel"))
        self.assertEqual(r["modelo"], "Facenet512")

    def test_corpo_que_nao_e_objeto(self):
        with self.assertRaises(ErroDeVerificacao) as contexto:
            verificacao.verificar(["x"], LIMITE)
        self.assertEqual(contexto.exception.codigo, "CORPO_INVALIDO")

    def test_falta_de_um_campo(self):
        with self.assertRaises(ErroDeVerificacao) as contexto:
            verificacao.verificar({"documento": imagem_b64()}, LIMITE)
        self.assertEqual(contexto.exception.codigo, "IMAGEM_VAZIA")
        self.assertIn("selfie", contexto.exception.mensagem)

    def test_imagem_que_o_opencv_nao_abre_vira_422(self):
        def comparador(*args, **kwargs):
            raise ValueError("Não consegui abrir a imagem enviada.")

        with self.assertRaises(ErroDeVerificacao) as contexto:
            verificacao.verificar(corpo(), LIMITE, comparador=comparador)
        self.assertEqual((contexto.exception.status, contexto.exception.codigo), (422, "IMAGEM_ILEGIVEL"))


class CarregarBytesTest(unittest.TestCase):
    """O comparador do protótipo aceita bytes, para a imagem nunca passar por disco."""

    def test_abre_bytes(self):
        saida = io.BytesIO()
        Image.new("RGB", (30, 20), (10, 20, 30)).save(saida, format="PNG")
        imagem = comparar_rosto._carregar(saida.getvalue())
        self.assertEqual(imagem.shape[:2], (20, 30))

    def test_bytes_invalidos(self):
        with self.assertRaises(ValueError):
            comparar_rosto._carregar(b"nao e imagem")

    def test_comparar_repassa_os_bytes_ao_verificador(self):
        recebidos = []

        def verificador(documento, selfie, modelo, detector, metrica):
            recebidos.append((documento, selfie))
            return 0.10, 0.40

        r = comparar_rosto.comparar(b"doc", b"self", verificador=verificador)
        self.assertEqual(recebidos, [(b"doc", b"self")])
        self.assertEqual(r["resultado"], "compativel")


class ProvaDeVidaTest(unittest.TestCase):
    def com_movimento(self):
        c = corpo()
        c["movimento"] = imagem_b64("JPEG", cor=(10, 10, 10))
        return c

    @staticmethod
    def vida(confirmada, motivo=None):
        chamadas = []

        def avaliar(selfie, movimento, detector, comparador):
            chamadas.append((selfie, movimento, detector))
            return {"confirmada": confirmada, "motivo": motivo}

        avaliar.chamadas = chamadas
        return avaliar

    def test_sem_movimento_nada_muda(self):
        r = verificacao.verificar(corpo(), LIMITE, comparador=comparador_fixo("compativel", razao=0.5),
                                  avaliador_vida=self.vida(False, "nao deve ser chamado"))
        self.assertEqual(r["resultado"], "compativel")
        self.assertNotIn("vivacidade", r)

    def test_vida_confirmada_mantem_o_resultado(self):
        r = verificacao.verificar(self.com_movimento(), LIMITE, comparador=comparador_fixo("compativel", razao=0.5),
                                  avaliador_vida=self.vida(True))
        self.assertEqual((r["resultado"], r["vivacidade"], r["precisa_revisao"]), ("compativel", "confirmada", False))

    def test_vida_nao_confirmada_rebaixa_compativel_para_revisar(self):
        r = verificacao.verificar(self.com_movimento(), LIMITE, comparador=comparador_fixo("compativel", razao=0.5),
                                  avaliador_vida=self.vida(False, "prova de vida: não houve movimento entre as duas fotos"))
        self.assertEqual((r["resultado"], r["vivacidade"], r["precisa_revisao"]), ("revisar", "nao_confirmada", True))
        self.assertIn("não houve movimento", r["motivo"])

    def test_vida_nao_confirmada_nao_mexe_em_diferente(self):
        r = verificacao.verificar(self.com_movimento(), LIMITE, comparador=comparador_fixo("diferente", razao=1.6),
                                  avaliador_vida=self.vida(False, "x"))
        self.assertEqual(r["resultado"], "diferente")

    def test_vida_nunca_transforma_revisar_em_compativel(self):
        r = verificacao.verificar(self.com_movimento(), LIMITE, comparador=comparador_fixo("revisar", razao=1.0),
                                  avaliador_vida=self.vida(True))
        self.assertEqual(r["resultado"], "revisar")

    def test_movimento_invalido_e_recusado_antes(self):
        c = corpo()
        c["movimento"] = "isto não é base64!!"
        with self.assertRaises(ErroDeVerificacao) as contexto:
            verificacao.verificar(c, LIMITE, comparador=comparador_fixo("compativel"), avaliador_vida=self.vida(True))
        self.assertIn("movimento", contexto.exception.mensagem)

    def test_motivos_se_juntam(self):
        r = verificacao.verificar(self.com_movimento(), LIMITE,
                                  comparador=comparador_fixo("revisar", motivo="rosto não detectado em documento"),
                                  avaliador_vida=self.vida(False, "prova de vida: x"))
        self.assertEqual(r["motivo"], "rosto não detectado em documento; prova de vida: x")

    def test_avaliador_recebe_as_duas_selfies(self):
        vida = self.vida(True)
        verificacao.verificar(self.com_movimento(), LIMITE, comparador=comparador_fixo("compativel"), avaliador_vida=vida)
        self.assertEqual(len(vida.chamadas), 1)
        self.assertIsInstance(vida.chamadas[0][0], bytes)
        self.assertIsInstance(vida.chamadas[0][1], bytes)


class FilaTest(unittest.TestCase):
    """Uma comparação por vez: quem chega com a vaga ocupada espera a vez em vez de ser recusado na hora."""

    def test_roda_na_hora_quando_ha_vaga(self):
        vagas = threading.BoundedSemaphore(1)
        self.assertEqual(verificacao.executar_com_fila(vagas, 0, lambda a, b: a + b, 2, 3), 5)
        self.assertTrue(vagas.acquire(blocking=False))  # a vaga foi devolvida

    def test_espera_a_vaga_liberar(self):
        vagas = threading.BoundedSemaphore(1)
        vagas.acquire()
        threading.Timer(0.3, vagas.release).start()
        inicio = time.monotonic()
        self.assertEqual(verificacao.executar_com_fila(vagas, 5, lambda: "ok"), "ok")
        self.assertGreaterEqual(time.monotonic() - inicio, 0.25)
        self.assertTrue(vagas.acquire(blocking=False))

    def test_recusa_com_429_depois_de_esperar_o_limite(self):
        vagas = threading.BoundedSemaphore(1)
        vagas.acquire()
        inicio = time.monotonic()
        with self.assertRaises(ErroDeVerificacao) as contexto:
            verificacao.executar_com_fila(vagas, 0.2, lambda: "nunca")
        self.assertEqual((contexto.exception.status, contexto.exception.codigo), (429, "SERVICO_OCUPADO"))
        self.assertGreaterEqual(time.monotonic() - inicio, 0.15)

    def test_espera_zero_recusa_de_imediato(self):
        vagas = threading.BoundedSemaphore(1)
        vagas.acquire()
        inicio = time.monotonic()
        with self.assertRaises(ErroDeVerificacao) as contexto:
            verificacao.executar_com_fila(vagas, 0, lambda: "nunca")
        self.assertEqual(contexto.exception.status, 429)
        self.assertLess(time.monotonic() - inicio, 0.2)

    def test_devolve_a_vaga_quando_a_funcao_falha(self):
        vagas = threading.BoundedSemaphore(1)
        for _ in range(3):
            with self.assertRaises(RuntimeError):
                verificacao.executar_com_fila(vagas, 0, self._falha)
        self.assertTrue(vagas.acquire(blocking=False))

    @staticmethod
    def _falha():
        raise RuntimeError("x")

    def test_duas_comparacoes_nao_rodam_ao_mesmo_tempo(self):
        vagas = threading.BoundedSemaphore(1)
        agora, maximo, trava = [0], [0], threading.Lock()

        def trabalho():
            with trava:
                agora[0] += 1
                maximo[0] = max(maximo[0], agora[0])
            time.sleep(0.05)
            with trava:
                agora[0] -= 1

        fios = [threading.Thread(target=verificacao.executar_com_fila, args=(vagas, 5, trabalho)) for _ in range(4)]
        for f in fios:
            f.start()
        for f in fios:
            f.join()
        self.assertEqual(maximo[0], 1)


class AquecimentoTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, verificacao, "_estado_do_aquecimento", "nao_iniciado")
        verificacao._estado_do_aquecimento = "nao_iniciado"

    def test_aquece_com_o_modelo_e_o_detector_configurados(self):
        vagas = threading.BoundedSemaphore(1)
        chamadas = []
        verificacao.aquecer(vagas, modelo="M", detector="D", carregador=lambda m, d: chamadas.append((m, d)))
        self.assertEqual(chamadas, [("M", "D")])
        self.assertEqual(verificacao.estado_do_aquecimento(), "pronto")
        self.assertTrue(vagas.acquire(blocking=False))

    def test_usa_o_modelo_e_o_detector_padrao(self):
        chamadas = []
        verificacao.aquecer(threading.BoundedSemaphore(1), carregador=lambda m, d: chamadas.append((m, d)))
        self.assertEqual(chamadas, [(verificacao.MODELO, verificacao.DETECTOR)])

    def test_falha_no_aquecimento_nao_derruba_o_servico(self):
        vagas = threading.BoundedSemaphore(1)

        def quebra(_m, _d):
            raise OSError("sem rede")

        verificacao.aquecer(vagas, carregador=quebra)  # não levanta
        self.assertEqual(verificacao.estado_do_aquecimento(), "falhou")
        self.assertTrue(vagas.acquire(blocking=False))

    def test_comparacao_que_chega_durante_o_aquecimento_espera(self):
        vagas = threading.BoundedSemaphore(1)
        carregando, liberar = threading.Event(), threading.Event()

        def devagar(_m, _d):
            carregando.set()
            liberar.wait(5)

        fio = verificacao.aquecer_em_segundo_plano(vagas, carregador=devagar)
        self.assertTrue(carregando.wait(5))
        self.assertEqual(verificacao.estado_do_aquecimento(), "em_andamento")

        resultado = []
        espera = threading.Thread(
            target=lambda: resultado.append(verificacao.executar_com_fila(vagas, 5, lambda: "comparou")))
        espera.start()
        time.sleep(0.2)
        self.assertEqual(resultado, [])  # ainda esperando o modelo carregar
        liberar.set()
        fio.join(5)
        espera.join(5)
        self.assertEqual(resultado, ["comparou"])
        self.assertEqual(verificacao.estado_do_aquecimento(), "pronto")

    def test_em_segundo_plano_devolve_na_hora(self):
        vagas = threading.BoundedSemaphore(1)
        liberar = threading.Event()
        inicio = time.monotonic()
        fio = verificacao.aquecer_em_segundo_plano(vagas, carregador=lambda m, d: liberar.wait(5))
        self.assertLess(time.monotonic() - inicio, 0.5)
        self.assertEqual(verificacao.estado_do_aquecimento(), "em_andamento")
        liberar.set()
        fio.join(5)


class CacheDaVerificacaoTest(unittest.TestCase):
    def test_comparacao_e_prova_de_vida_rodam_dentro_do_mesmo_cache(self):
        vistos = []

        def comparador(documento, selfie, modelo=None, detector=None):
            vistos.append(comparar_rosto._cache_de_rostos.get())
            return {"modelo": modelo, "detector": detector, "metrica": "cosine", "resultado": "compativel"}

        def avaliador(selfie, movimento, detector, comparar):
            comparar(selfie, movimento)
            vistos.append(comparar_rosto._cache_de_rostos.get())
            return {"confirmada": True, "motivo": None}

        dados = {**corpo(), "movimento": imagem_b64()}
        verificacao.verificar(dados, LIMITE, comparador=comparador, avaliador_vida=avaliador)
        self.assertEqual(len(vistos), 3)
        self.assertTrue(all(v is not None for v in vistos))
        self.assertTrue(all(v is vistos[0] for v in vistos))  # o mesmo cache nas três chamadas
        self.assertIsNone(comparar_rosto._cache_de_rostos.get())  # descartado ao terminar

    def test_o_cache_e_descartado_mesmo_quando_a_verificacao_falha(self):
        def quebra(*_a, **_k):
            raise ValueError("ilegível")

        with self.assertRaises(ErroDeVerificacao):
            verificacao.verificar(corpo(), LIMITE, comparador=quebra)
        self.assertIsNone(comparar_rosto._cache_de_rostos.get())


class TemposDaVerificacaoTest(unittest.TestCase):
    def test_registra_o_tempo_de_cada_etapa_sem_dados_pessoais(self):
        def comparador(documento, selfie, modelo=None, detector=None):
            return {"modelo": modelo, "detector": detector, "metrica": "cosine", "resultado": "compativel"}

        def avaliador(selfie, movimento, detector, comparar):
            return {"confirmada": True, "motivo": None}

        dados = {**corpo(), "movimento": imagem_b64()}
        with self.assertLogs("facial", level="INFO") as registro:
            verificacao.verificar(dados, LIMITE, comparador=comparador, avaliador_vida=avaliador)
            verificacao.verificar(corpo(), LIMITE, comparador=comparador)
        linhas = [l for l in registro.output if "facial etapas" in l]
        self.assertEqual(len(linhas), 2)
        for linha in linhas:
            for chave in ("comparacao_ms=", "vida_ms=", "detector=", "modelo="):
                self.assertIn(chave, linha)
        self.assertNotIn("vida_ms=-", linhas[0])  # com movimento mede a prova de vida
        self.assertIn("vida_ms=-", linhas[1])     # sem movimento não há prova de vida
        self.assertNotIn(imagem_b64(), "\n".join(registro.output))


if __name__ == "__main__":
    unittest.main()
