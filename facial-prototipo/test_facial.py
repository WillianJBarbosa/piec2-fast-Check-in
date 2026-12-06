"""Testes da decisão e do fluxo, sem precisar do DeepFace instalado.

Rode com:  python -m unittest -v
"""
import os
import sys
import types
import unittest
from unittest import mock

import cv2
import numpy as np

import avaliar_pares
import calibrar_limites
import comparar_rosto
import vivacidade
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


class CacheDeDeteccaoTest(unittest.TestCase):
    """A detecção do rosto é a parte lenta: dentro de uma verificação, a mesma foto só é detectada uma vez."""

    def setUp(self):
        self.chamadas = []
        chamadas = self.chamadas

        class DeepFaceFalso:
            @staticmethod
            def extract_faces(img_path, detector_backend, enforce_detection, align):
                chamadas.append(detector_backend)
                if not img_path.any():  # imagem toda preta = sem rosto
                    raise ValueError("Face could not be detected")
                return [{"facial_area": {"x": 10, "y": 10, "w": 80, "h": 90,
                                         "left_eye": (30, 40), "right_eye": (70, 40)}}]

        modulo = types.ModuleType("deepface")
        modulo.DeepFace = DeepFaceFalso
        patcher = mock.patch.dict(sys.modules, {"deepface": modulo})
        patcher.start()
        self.addCleanup(patcher.stop)

    @staticmethod
    def foto(valor=100, tamanho=(120, 100)):
        return np.full((*tamanho, 3), valor, dtype=np.uint8)

    def test_sem_rosto_normal_nao_gera_aviso_e_erro_estranho_do_detector_aparece_no_log(self):
        preta = np.zeros((120, 100, 3), dtype=np.uint8)
        with mock.patch.object(comparar_rosto.log, "warning") as aviso:
            with self.assertRaises(ValueError):
                comparar_rosto.achar_rostos(preta, "retinaface")  # "Face could not be detected": caso normal
            aviso.assert_not_called()
            sys.modules["deepface"].DeepFace.extract_faces = staticmethod(
                lambda **k: (_ for _ in ()).throw(ValueError("A KerasTensor cannot be used as input to a TensorFlow function")))
            with self.assertRaises(ValueError):
                comparar_rosto.achar_rostos(self.foto(), "retinaface")
            aviso.assert_called_once()
            texto = aviso.call_args[0][0] % aviso.call_args[0][1:]
        self.assertIn("KerasTensor", texto)
        self.assertIn("retinaface", texto)

    def test_sem_cache_detecta_toda_vez(self):
        img = self.foto()
        comparar_rosto.achar_rostos(img, "retinaface")
        comparar_rosto.achar_rostos(img, "retinaface")
        self.assertEqual(len(self.chamadas), 2)

    def test_com_cache_detecta_a_mesma_foto_uma_vez(self):
        with comparar_rosto.cache_de_deteccoes():
            a = comparar_rosto.achar_rostos(self.foto(), "retinaface")
            b = comparar_rosto.achar_rostos(self.foto(), "retinaface")  # outra matriz, mesmo conteúdo
        self.assertEqual(len(self.chamadas), 1)
        self.assertEqual(a, b)

    def test_fotos_diferentes_ou_detectores_diferentes_nao_se_misturam(self):
        with comparar_rosto.cache_de_deteccoes():
            comparar_rosto.achar_rostos(self.foto(100), "retinaface")
            comparar_rosto.achar_rostos(self.foto(101), "retinaface")
            comparar_rosto.achar_rostos(self.foto(100), "opencv")
            comparar_rosto.achar_rostos(self.foto(100, tamanho=(100, 120)), "retinaface")  # mesmos bytes, outro formato
        self.assertEqual(len(self.chamadas), 4)

    def test_foto_sem_rosto_tambem_nao_e_detectada_de_novo(self):
        with comparar_rosto.cache_de_deteccoes():
            for _ in range(3):
                with self.assertRaises(ValueError):
                    comparar_rosto.achar_rostos(self.foto(0), "retinaface")
        self.assertEqual(len(self.chamadas), 1)

    def test_o_cache_some_ao_sair_do_bloco(self):
        with comparar_rosto.cache_de_deteccoes():
            comparar_rosto.achar_rostos(self.foto(), "retinaface")
        self.assertIsNone(comparar_rosto._cache_de_rostos.get())
        comparar_rosto.achar_rostos(self.foto(), "retinaface")
        self.assertEqual(len(self.chamadas), 2)

    def test_blocos_aninhados_ou_seguidos_nao_compartilham_detecoes(self):
        with comparar_rosto.cache_de_deteccoes():
            comparar_rosto.achar_rostos(self.foto(), "retinaface")
        with comparar_rosto.cache_de_deteccoes():
            comparar_rosto.achar_rostos(self.foto(), "retinaface")
        self.assertEqual(len(self.chamadas), 2)

    def test_comparacao_e_prova_de_vida_dividem_a_deteccao_da_selfie(self):
        selfie = cv2.imencode(".png", self.foto(90))[1].tobytes()
        with comparar_rosto.cache_de_deteccoes():
            comparar_rosto._recortar_rosto(comparar_rosto._carregar(selfie), "retinaface", "selfie")  # comparação
            vivacidade.medir_pose(selfie, "retinaface")                                                # prova de vida
            comparar_rosto._recortar_rosto(comparar_rosto._carregar(selfie), "retinaface", "selfie")  # selfie x movimento
        self.assertEqual(len(self.chamadas), 1)

    def test_sem_rosto_continua_virando_rosto_nao_detectado(self):
        preta = cv2.imencode(".png", self.foto(0))[1].tobytes()
        with comparar_rosto.cache_de_deteccoes():
            with self.assertRaises(RostoNaoDetectado):
                comparar_rosto._recortar_rosto(comparar_rosto._carregar(preta), "retinaface", "selfie")
            with self.assertRaises(RostoNaoDetectado):
                vivacidade.medir_pose(preta, "retinaface")
        self.assertEqual(len(self.chamadas), 1)


class DetectorDeReservaTest(unittest.TestCase):
    """O detector rápido (yunet) vai na frente; se ele não achar o rosto, a comparação é refeita com o lento (retinaface)."""

    def setUp(self):
        self.extracoes = []   # detectores usados em extract_faces
        self.verificacoes = []  # detectores usados em verify
        extracoes, verificacoes = self.extracoes, self.verificacoes

        class DeepFaceFalso:
            @staticmethod
            def extract_faces(img_path, detector_backend, enforce_detection, align):
                extracoes.append(detector_backend)
                # imagem de valor 50 = rosto difícil: só o retinaface acha; valor 0 = sem rosto para ninguém
                if not img_path.any() or (detector_backend == "yunet" and int(img_path.max()) == 50):
                    raise ValueError("Face could not be detected")
                return [{"facial_area": {"x": 10, "y": 10, "w": 80, "h": 90,
                                         "left_eye": (30, 40), "right_eye": (70, 40)}}]

            @staticmethod
            def verify(img1_path, img2_path, model_name, detector_backend, distance_metric, enforce_detection, align):
                verificacoes.append(detector_backend)
                return {"distance": 0.2, "threshold": 0.68}

        modulo = types.ModuleType("deepface")
        modulo.DeepFace = DeepFaceFalso
        patcher = mock.patch.dict(sys.modules, {"deepface": modulo})
        patcher.start()
        self.addCleanup(patcher.stop)
        ambiente = mock.patch.dict(os.environ)
        ambiente.start()
        self.addCleanup(ambiente.stop)
        os.environ.pop("FACIAL_DETECTOR_RESERVA", None)

    @staticmethod
    def png(valor):
        return cv2.imencode(".png", np.full((120, 100, 3), valor, dtype=np.uint8))[1].tobytes()

    def comparar(self, doc, selfie, detector="yunet"):
        with comparar_rosto.cache_de_deteccoes():
            return comparar_rosto.comparar(self.png(doc), self.png(selfie), modelo="ArcFace", detector=detector)

    def test_detector_principal_acha_o_rosto_e_a_reserva_nem_e_usada(self):
        os.environ["FACIAL_DETECTOR_RESERVA"] = "retinaface"
        r = self.comparar(100, 90)
        self.assertEqual(r["resultado"], "compativel")
        self.assertEqual(set(self.extracoes), {"yunet"})
        self.assertEqual(self.verificacoes, ["yunet"])

    def test_sem_rosto_no_principal_a_comparacao_e_refeita_com_a_reserva(self):
        os.environ["FACIAL_DETECTOR_RESERVA"] = "RetinaFace"  # maiúsculas e espaços não atrapalham
        with mock.patch.object(comparar_rosto.log, "info") as info:
            r = self.comparar(50, 90)  # o rosto do documento é "difícil"
        self.assertEqual(r["resultado"], "compativel")
        self.assertEqual(self.verificacoes, ["retinaface"])
        self.assertIn("retinaface", self.extracoes)
        info.assert_called_once()
        texto = info.call_args[0][0] % info.call_args[0][1:]
        self.assertIn("documento", texto)
        self.assertIn("reserva", texto)

    def test_sem_reserva_configurada_o_comportamento_e_o_de_sempre(self):
        r = self.comparar(50, 90)
        self.assertEqual(r["resultado"], "revisar")
        self.assertIn("documento", r["motivo"])
        self.assertEqual(self.verificacoes, [])
        self.assertEqual(set(self.extracoes), {"yunet"})

    def test_reserva_igual_ao_principal_nao_repete_a_deteccao(self):
        os.environ["FACIAL_DETECTOR_RESERVA"] = "yunet"
        self.assertIsNone(comparar_rosto.detector_reserva("yunet"))
        r = self.comparar(50, 90)
        self.assertEqual(r["resultado"], "revisar")
        # O documento é tentado como veio e girado (a foto pode estar deitada): imagem uniforme tem só dois formatos, e o
        # cache evita repetir os giros iguais. O que importa aqui é que o detector principal não ganha uma segunda rodada.
        self.assertEqual(self.extracoes.count("yunet"), 2)

    def test_reserva_vazia_ou_so_espacos_conta_como_nao_configurada(self):
        for valor in ("", "   "):
            os.environ["FACIAL_DETECTOR_RESERVA"] = valor
            self.assertIsNone(comparar_rosto.detector_reserva("yunet"))

    def test_se_a_reserva_tambem_nao_acha_vai_para_revisao_e_nao_reprova(self):
        os.environ["FACIAL_DETECTOR_RESERVA"] = "retinaface"
        r = self.comparar(0, 90)  # imagem preta: ninguém acha rosto
        self.assertEqual(r["resultado"], "revisar")
        self.assertIn("documento", r["motivo"])
        self.assertEqual(self.verificacoes, [])

    def test_prova_de_vida_tambem_tenta_a_reserva(self):
        os.environ["FACIAL_DETECTOR_RESERVA"] = "retinaface"
        pose = vivacidade.medir_pose(self.png(50), "yunet")
        self.assertAlmostEqual(pose["razao_olhos"], 0.5, places=2)
        self.assertEqual(self.extracoes, ["yunet", "retinaface"])

    def test_prova_de_vida_sem_reserva_ou_sem_rosto_em_nenhum_levanta_o_erro_de_sempre(self):
        with self.assertRaises(RostoNaoDetectado):
            vivacidade.medir_pose(self.png(50), "yunet")
        os.environ["FACIAL_DETECTOR_RESERVA"] = "retinaface"
        with self.assertRaises(RostoNaoDetectado):
            vivacidade.medir_pose(self.png(0), "yunet")


class FotoDeitadaNoDocumentoTest(unittest.TestCase):
    """Em alguns RGs a foto é impressa deitada. O rosto do documento é procurado também girado em 90 e 180 graus."""

    def setUp(self):
        self.tamanhos = []  # formato de cada imagem passada ao detector
        tamanhos = self.tamanhos

        class DeepFaceFalso:
            @staticmethod
            def extract_faces(img_path, detector_backend, enforce_detection, align):
                tamanhos.append(img_path.shape[:2])
                altura, largura = img_path.shape[:2]
                claro = img_path[:, :, 0] > 200  # a "cabeça" é o bloco claro
                if not claro.any():
                    raise ValueError("Face could not be detected")
                ys, xs = np.nonzero(claro)
                lado = "cima" if ys.mean() < altura / 2 else "baixo"
                # cabeça para cima = rosto em pé (nota alta); de ponta-cabeça o detector acha com pouca certeza;
                # deitada (cabeça para os lados) ele não acha nada
                nota = {"cima": 0.99, "baixo": 0.6}.get(lado) if abs(xs.mean() - largura / 2) < largura / 4 else None
                if nota is None:
                    raise ValueError("Face could not be detected")
                return [{"facial_area": {"x": int(xs.min()), "y": int(ys.min()), "w": int(xs.max() - xs.min() + 1),
                                         "h": int(ys.max() - ys.min() + 1)}, "confidence": nota}]

        modulo = types.ModuleType("deepface")
        modulo.DeepFace = DeepFaceFalso
        patcher = mock.patch.dict(sys.modules, {"deepface": modulo})
        patcher.start()
        self.addCleanup(patcher.stop)

    @staticmethod
    def documento(cabeca):
        """Imagem 200x300 (altura x largura) com a cabeça (bloco claro 40x40) em cima, embaixo, à esquerda ou à direita."""
        img = np.full((200, 300, 3), 60, dtype=np.uint8)
        y, x = {"cima": (10, 130), "baixo": (150, 130), "esquerda": (80, 10), "direita": (80, 250)}[cabeca]
        img[y:y + 40, x:x + 40] = 255
        return img

    def recorte(self, img, girar=True):
        with comparar_rosto.cache_de_deteccoes():
            return comparar_rosto._recortar_rosto(img, "retinaface", "documento", altura_minima=1, girar=girar)

    def test_foto_em_pe_e_detectada_uma_vez_so(self):
        self.recorte(self.documento("cima"))
        self.assertEqual(len(self.tamanhos), 1)  # documento normal: nenhuma detecção a mais

    def test_foto_deitada_para_cada_lado_e_de_ponta_cabeca_e_achada(self):
        for cabeca in ("esquerda", "direita", "baixo"):
            with self.subTest(cabeca=cabeca):
                recorte = self.recorte(self.documento(cabeca))
                self.assertGreaterEqual(recorte.shape[0], 40)
                self.assertTrue((recorte[:, :, 0] > 200).sum() >= 40 * 40, "o recorte tem o bloco claro inteiro")

    def test_o_recorte_vem_da_imagem_girada_e_nao_da_original(self):
        recorte = self.recorte(self.documento("direita"))
        self.assertTrue(recorte[:, :, 0].max() == 255)
        # a folga de 25% em volta do rosto é de fundo (60), que existe nos quatro lados do recorte da imagem girada
        self.assertEqual(int(recorte[0, 0, 0]), 60)

    def test_sem_rosto_em_nenhuma_orientacao_vira_rosto_nao_detectado(self):
        sem_rosto = (np.arange(200 * 300 * 3) % 150 + 20).astype(np.uint8).reshape(200, 300, 3)  # nada claro, nada simétrico
        with self.assertRaises(RostoNaoDetectado):
            self.recorte(sem_rosto)
        self.assertEqual(len(self.tamanhos), 4)  # como veio e as três voltas

    def test_ponta_cabeca_com_nota_baixa_perde_para_a_orientacao_com_nota_alta(self):
        """Com uma detecção fraca na imagem como veio, ainda se procura uma melhor: a de nota maior vence."""
        img = self.documento("baixo")
        recorte = self.recorte(img)
        self.assertEqual(len(self.tamanhos), 4)  # a nota 0,6 não encerra a busca; a girada em 180 graus (0,99) vence
        self.assertTrue((recorte[:, :, 0] > 200).sum() >= 40 * 40)

    def test_giro_aparece_no_log_so_quando_houve(self):
        with mock.patch.object(comparar_rosto.log, "info") as info:
            self.recorte(self.documento("cima"))
        info.assert_not_called()
        with mock.patch.object(comparar_rosto.log, "info") as info:
            self.recorte(self.documento("direita"))
        info.assert_called_once()
        texto = info.call_args[0][0] % info.call_args[0][1:]
        self.assertIn("anti-horario", texto)
        self.assertIn("0.99", texto)

    def test_selfie_nao_gira(self):
        with self.assertRaises(RostoNaoDetectado):
            self.recorte(self.documento("direita"), girar=False)
        self.assertEqual(len(self.tamanhos), 1)

    def test_comparacao_gira_so_o_documento(self):
        chamadas = []
        original = comparar_rosto._recortar_rosto

        def espiao(img, detector, onde, *args, **kwargs):
            chamadas.append((onde, kwargs.get("girar", False)))
            return original(img, detector, onde, *args, **kwargs)

        modulo = sys.modules["deepface"]
        modulo.DeepFace.verify = staticmethod(lambda **kw: {"distance": 0.2, "threshold": 0.68})
        png = lambda cabeca: cv2.imencode(".png", self.documento(cabeca))[1].tobytes()  # noqa: E731
        with mock.patch.object(comparar_rosto, "_recortar_rosto", espiao), comparar_rosto.cache_de_deteccoes():
            r = comparar_rosto.comparar(png("direita"), png("cima"), modelo="ArcFace", detector="retinaface")
        self.assertEqual(r["resultado"], "compativel")
        self.assertEqual(chamadas, [("documento", True), ("selfie", False)])


if __name__ == "__main__":
    unittest.main()
