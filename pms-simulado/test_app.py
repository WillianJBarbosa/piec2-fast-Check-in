"""Testes do PMS simulado. Dados sinteticos. Rodar: python -m unittest -v"""
import json
import threading
import unittest
import urllib.error
import urllib.request

from app import PmsSimulado, criar_servidor


def corpo(fnrh_id="fnrh-1", **mudancas):
    dados = {
        "fnrh_id": fnrh_id, "estadia_id": "est-1", "hotel_id": "hot-1",
        "entrada": "2026-12-03", "saida": "2026-12-05",
        "hospede": {"nome": "PESSOA DE TESTE", "cpf": "11144477735",
                    "data_nascimento": "1985-09-03", "documento_tipo": "CNH",
                    "documento_numero": "TESTE-123"},
    }
    dados.update(mudancas)
    return json.dumps(dados).encode("utf-8")


class RegrasTest(unittest.TestCase):
    def setUp(self):
        self.pms = PmsSimulado()

    def test_primeiro_envio_cria_recibo(self):
        status, resposta = self.pms.receber("k1", corpo())
        self.assertEqual(201, status)
        self.assertEqual({"recibo": "PMS-000001", "duplicado": False}, resposta)

    def test_envio_repetido_nao_duplica(self):
        self.pms.receber("k1", corpo())
        status, resposta = self.pms.receber("k1", corpo())
        self.assertEqual(200, status)
        self.assertEqual({"recibo": "PMS-000001", "duplicado": True}, resposta)
        self.assertEqual(1, self.pms.listar()["total"])

    def test_mesma_chave_com_corpo_diferente_e_recusada(self):
        self.pms.receber("k1", corpo())
        status, resposta = self.pms.receber("k1", corpo(saida="2026-12-06"))
        self.assertEqual(422, status)
        self.assertEqual("CHAVE_REUTILIZADA", resposta["codigo"])

    def test_mesma_fnrh_com_outra_chave_e_recusada(self):
        self.pms.receber("k1", corpo())
        status, resposta = self.pms.receber("k2", corpo())
        self.assertEqual(409, status)
        self.assertEqual("FNRH_DUPLICADA", resposta["codigo"])
        self.assertEqual(1, self.pms.listar()["total"])

    def test_fnrhs_diferentes_geram_recibos_diferentes(self):
        self.pms.receber("k1", corpo("fnrh-1"))
        _, resposta = self.pms.receber("k2", corpo("fnrh-2"))
        self.assertEqual("PMS-000002", resposta["recibo"])

    def test_sem_chave_de_idempotencia(self):
        self.assertEqual(400, self.pms.receber(None, corpo())[0])
        self.assertEqual(400, self.pms.receber("  ", corpo())[0])

    def test_json_invalido(self):
        self.assertEqual(400, self.pms.receber("k1", b"isto nao e json")[0])
        self.assertEqual(400, self.pms.receber("k1", b"[1, 2]")[0])

    def test_campo_obrigatorio_ausente_nao_ecoa_valores(self):
        dados = json.loads(corpo())
        del dados["hospede"]["nome"]
        status, resposta = self.pms.receber("k1", json.dumps(dados).encode())
        self.assertEqual(422, status)
        self.assertEqual("Campo obrigatorio ausente: hospede.nome", resposta["mensagem"])
        self.assertNotIn("11144477735", json.dumps(resposta))

    def test_falhas_iniciais_nao_gravam_nada(self):
        pms = PmsSimulado(falhas_iniciais=2)
        self.assertEqual(503, pms.receber("k1", corpo())[0])
        self.assertEqual(503, pms.receber("k1", corpo())[0])
        self.assertEqual(0, pms.listar()["total"])
        self.assertEqual(201, pms.receber("k1", corpo())[0])
        self.assertEqual(1, pms.listar()["total"])

    def test_lista_nao_traz_dados_pessoais(self):
        self.pms.receber("k1", corpo())
        texto = json.dumps(self.pms.listar())
        for dado in ("PESSOA DE TESTE", "11144477735", "TESTE-123"):
            self.assertNotIn(dado, texto)

    def test_chave_de_api(self):
        pms = PmsSimulado(api_key="segredo")
        self.assertTrue(pms.autorizado("segredo"))
        self.assertFalse(pms.autorizado("outra"))
        self.assertFalse(pms.autorizado(None))
        self.assertTrue(PmsSimulado().autorizado(None))


class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pms = PmsSimulado(api_key="segredo")
        cls.servidor = criar_servidor(cls.pms, "127.0.0.1", 0)
        cls.url = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def setUp(self):
        self.pms.limpar()

    def pedir(self, metodo, caminho, dados=None, chave_api="segredo", idem=None):
        cabecalhos = {"Content-Type": "application/json"}
        if chave_api:
            cabecalhos["X-Api-Key"] = chave_api
        if idem:
            cabecalhos["Idempotency-Key"] = idem
        pedido = urllib.request.Request(self.url + caminho, data=dados, method=metodo, headers=cabecalhos)
        try:
            with urllib.request.urlopen(pedido, timeout=5) as resposta:
                return resposta.status, json.loads(resposta.read())
        except urllib.error.HTTPError as erro:
            return erro.code, json.loads(erro.read())

    def test_saude_nao_exige_chave(self):
        self.assertEqual((200, {"status": "ok"}), self.pedir("GET", "/health", chave_api=None))

    def test_envio_duas_vezes_chega_uma_vez(self):
        self.assertEqual(201, self.pedir("POST", "/api/v1/fnrh", corpo(), idem="fnrh-1")[0])
        status, resposta = self.pedir("POST", "/api/v1/fnrh", corpo(), idem="fnrh-1")
        self.assertEqual((200, True), (status, resposta["duplicado"]))
        self.assertEqual(1, self.pedir("GET", "/api/v1/fnrh")[1]["total"])

    def test_sem_chave_de_api_responde_401(self):
        self.assertEqual(401, self.pedir("POST", "/api/v1/fnrh", corpo(), chave_api=None, idem="k")[0])
        self.assertEqual(401, self.pedir("GET", "/api/v1/fnrh", chave_api="errada")[0])

    def test_rota_inexistente(self):
        self.assertEqual(404, self.pedir("GET", "/nada")[0])

    def test_limpar(self):
        self.pedir("POST", "/api/v1/fnrh", corpo(), idem="k1")
        self.assertEqual(0, self.pedir("DELETE", "/api/v1/fnrh")[1]["total"])


if __name__ == "__main__":
    unittest.main()
