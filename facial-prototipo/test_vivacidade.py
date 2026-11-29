"""Testes da prova de vida sem DeepFace: as poses são números inventados.

Rode com:  python -m unittest -v
"""
import unittest

import vivacidade
from comparar_rosto import RostoNaoDetectado
from vivacidade import SemPontosDoRosto, avaliar, houve_movimento, pose_de


def area(x=100, y=100, w=200, h=250, olho_e=(150, 170), olho_d=(250, 170)):
    return {"x": x, "y": y, "w": w, "h": h, "left_eye": olho_e, "right_eye": olho_d}


FRENTE = pose_de(area())
# Cabeça virada: olhos mais próximos entre si e deslocados para um lado da caixa.
VIRADO = pose_de(area(olho_e=(135, 170), olho_d=(205, 170)))
IGUAL = pose_de(area())

def mesma_pessoa(*_):
    return {"resultado": "compativel"}


def pessoa_diferente(*_):
    return {"resultado": "diferente"}


class PoseTest(unittest.TestCase):
    def test_rosto_de_frente_tem_desvio_perto_de_zero(self):
        self.assertAlmostEqual(FRENTE["desvio"], 0.0, places=2)
        self.assertAlmostEqual(FRENTE["razao_olhos"], 0.5, places=2)

    def test_sem_olhos_levanta(self):
        with self.assertRaises(SemPontosDoRosto):
            pose_de({"x": 0, "y": 0, "w": 100, "h": 100, "left_eye": None, "right_eye": None})

    def test_olhos_no_mesmo_ponto_levanta(self):
        with self.assertRaises(SemPontosDoRosto):
            pose_de(area(olho_e=(150, 170), olho_d=(150, 170)))


class MovimentoTest(unittest.TestCase):
    def test_virar_o_rosto_conta_como_movimento(self):
        moveu, indices = houve_movimento(FRENTE, VIRADO)
        self.assertTrue(moveu, indices)

    def test_duas_fotos_iguais_nao_contam(self):
        moveu, _ = houve_movimento(FRENTE, IGUAL)
        self.assertFalse(moveu)

    def test_tremida_pequena_nao_conta(self):
        quase = pose_de(area(olho_e=(151, 171), olho_d=(251, 171)))
        self.assertFalse(houve_movimento(FRENTE, quase)[0])

    def test_limites_podem_ser_trocados(self):
        self.assertFalse(houve_movimento(FRENTE, VIRADO, min_olhos=0.9, min_desloc=0.9)[0])


class AvaliarTest(unittest.TestCase):
    def medidor(self, poses):
        fila = iter(poses)
        return lambda _imagem, _detector: next(fila)

    def test_confirmada(self):
        r = avaliar(b"a", b"b", "x", mesma_pessoa, medidor=self.medidor([FRENTE, VIRADO]))
        self.assertEqual(r, {"confirmada": True, "motivo": None})

    def test_sem_movimento_nao_confirma(self):
        r = avaliar(b"a", b"b", "x", mesma_pessoa, medidor=self.medidor([FRENTE, IGUAL]))
        self.assertFalse(r["confirmada"])
        self.assertIn("não houve movimento", r["motivo"])

    def test_pessoas_diferentes_nao_confirma(self):
        r = avaliar(b"a", b"b", "x", pessoa_diferente, medidor=self.medidor([FRENTE, VIRADO]))
        self.assertFalse(r["confirmada"])
        self.assertIn("pessoas diferentes", r["motivo"])

    def test_sem_rosto_nao_confirma_e_nao_quebra(self):
        def sem_rosto(_i, _d):
            raise RostoNaoDetectado("foto")
        r = avaliar(b"a", b"b", "x", mesma_pessoa, medidor=sem_rosto)
        self.assertFalse(r["confirmada"])

    def test_sem_olhos_nao_confirma_e_nao_quebra(self):
        def sem_olhos(_i, _d):
            raise SemPontosDoRosto()
        r = avaliar(b"a", b"b", "x", mesma_pessoa, medidor=sem_olhos)
        self.assertFalse(r["confirmada"])
        self.assertIn("olhos", r["motivo"])


if __name__ == "__main__":
    unittest.main()
