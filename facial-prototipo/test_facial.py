"""Testes da decisão e do fluxo, sem precisar do DeepFace instalado.

Rode com:  python -m unittest -v
"""
import unittest

import avaliar_pares
import calibrar_limites
import comparar_rosto
from comparar_rosto import RostoNaoDetectado
from decisao import classificar


class DecisaoTest(unittest.TestCase):
    def test_tres_niveis(self):
        self.assertEqual(classificar(0.10, 0.30), "compativel")
        self.assertEqual(classificar(0.30, 0.30), "revisar")   # no limiar do modelo ainda vai para revisão
        self.assertEqual(classificar(0.40, 0.30), "diferente")

    def test_fronteiras(self):
        # Evita valores exatamente na borda, por causa do arredondamento de decimais.
        self.assertEqual(classificar(0.25, 0.30), "compativel")   # 83% do limiar
        self.assertEqual(classificar(0.27, 0.30), "revisar")      # 90%
        self.assertEqual(classificar(0.34, 0.30), "revisar")      # 113%
        self.assertEqual(classificar(0.36, 0.30), "diferente")    # 120%

    def test_limiar_invalido(self):
        with self.assertRaises(ValueError):
            classificar(0.1, 0)


class FluxoTest(unittest.TestCase):
    def test_resultado_com_distancia_e_razao(self):
        r = comparar_rosto.comparar("d.png", "s.jpg", verificador=lambda *a: (0.12, 0.30))
        self.assertEqual(r["resultado"], "compativel")
        self.assertEqual(r["razao"], 0.4)

    def test_limiar_informado_vale_mais_que_o_do_modelo(self):
        r = comparar_rosto.comparar("d.png", "s.jpg", limiar=0.13, verificador=lambda *a: (0.12, 0.30))
        self.assertEqual(r["resultado"], "revisar")

    def test_rosto_nao_detectado_vai_para_revisao_e_nao_reprova(self):
        def sem_rosto(*args):
            raise RostoNaoDetectado("selfie")

        r = comparar_rosto.comparar("d.png", "s.jpg", verificador=sem_rosto)
        self.assertEqual(r["resultado"], "revisar")
        self.assertIn("selfie", r["motivo"])


class ResumoTest(unittest.TestCase):
    def test_contagem(self):
        linhas = [
            ("mesma", "compativel"),      # acerto
            ("diferente", "diferente"),   # acerto
            ("mesma", "revisar"),         # revisão
            ("diferente", "compativel"),  # falso aceite (grave)
            ("mesma", "diferente"),       # falso rejeito
        ]
        self.assertEqual(avaliar_pares.resumir(linhas), {
            "total": 5, "acertos": 2, "revisar": 1, "falso_aceite": 1, "falso_rejeito": 1})


class CalibracaoTest(unittest.TestCase):
    # Razões inventadas: mesma pessoa de 0.55 a 0.95; pessoas diferentes de 1.20 a 1.60.
    PARES = ([("mesma", r) for r in (0.55, 0.62, 0.70, 0.78, 0.84, 0.95)]
             + [("diferente", r) for r in (1.20, 1.30, 1.45, 1.60)])

    def test_conta_cada_tipo_de_erro(self):
        pares = [("mesma", 0.5), ("diferente", 1.4), ("mesma", 1.0), ("diferente", 0.5), ("mesma", 1.4)]
        self.assertEqual(calibrar_limites.avaliar_margens(pares, 0.85, 1.15), {
            "acertos": 2, "revisar": 1, "falso_aceite": 1, "falso_rejeito": 1})

    def test_varredura_nunca_escolhe_margem_com_falso_aceite(self):
        _, melhor = calibrar_limites.varrer(self.PARES)
        self.assertEqual(melhor["falso_aceite"], 0)
        self.assertEqual(melhor["falso_rejeito"], 0)
        self.assertLess(melhor["compativel"], 1.20)  # não aceita como compatível quem está a 1.20

    def test_sem_margem_segura_nao_recomenda_nada(self):
        # Uma pessoa diferente com razão 0.30 é aceita por qualquer margem compatível >= 0.50.
        pares = [("mesma", 0.4), ("diferente", 0.30)]
        _, melhor = calibrar_limites.varrer(pares, compativeis=[0.50, 0.85], diferentes=[1.15])
        self.assertIsNone(melhor)

    def test_teto_impede_afrouxar_a_margem(self):
        _, melhor = calibrar_limites.varrer(self.PARES, teto_compativel=0.85)
        self.assertLessEqual(melhor["compativel"], 0.85)

    def test_poucos_pares_geram_aviso(self):
        self.assertTrue(any("menos de 30" in a for a in calibrar_limites.avisos(self.PARES)))

    def test_margens_vem_do_ambiente(self):
        import importlib, os
        os.environ["FACIAL_MARGEM_COMPATIVEL"] = "0.7"
        os.environ["FACIAL_MARGEM_DIFERENTE"] = "1.3"
        try:
            import decisao
            importlib.reload(decisao)
            self.assertEqual((decisao.MARGEM_COMPATIVEL, decisao.MARGEM_DIFERENTE), (0.7, 1.3))
        finally:
            del os.environ["FACIAL_MARGEM_COMPATIVEL"], os.environ["FACIAL_MARGEM_DIFERENTE"]
            importlib.reload(decisao)


if __name__ == "__main__":
    unittest.main()
