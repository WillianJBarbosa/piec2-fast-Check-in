"""Testes do extrator com saídas de OCR de modelos diferentes (dados fictícios).

Rode com:  python -m unittest -v
"""
import unittest
from datetime import date

import extrator

HOJE = date(2026, 11, 9)


def campo(resultado, nome):
    return resultado["campos"][nome]["valor"]


class CpfTest(unittest.TestCase):
    def test_digitos_verificadores(self):
        self.assertTrue(extrator.cpf_valido("52998224725"))
        self.assertTrue(extrator.cpf_valido("11144477735"))
        self.assertFalse(extrator.cpf_valido("52998224724"))
        self.assertFalse(extrator.cpf_valido("11111111111"))
        self.assertFalse(extrator.cpf_valido("123"))


class ModelosDeDocumentoTest(unittest.TestCase):
    def test_cnh_antiga_com_rg_e_registro(self):
        linhas = [
            "REPUBLICA FEDERATIVA DO BRASIL",
            "CARTEIRA NACIONAL DE HABILITAÇÃO",
            "NOME",
            "MARIA APARECIDA DOS SANTOS",
            "DOC. IDENTIDADE / ORG. EMISSOR / UF",
            "12.345.678-9 SSP SP",
            "CPF DATA NASCIMENTO",
            "529.982.247-25 12/04/1990",
            "REGISTRO",
            "04512345678",
            "VALIDADE 10/05/2030 1ª HABILITAÇÃO 15/06/2010",
        ]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(r["tipo_documento"], "CNH")
        self.assertEqual(campo(r, "nome"), "MARIA APARECIDA DOS SANTOS")
        self.assertEqual(campo(r, "cpf"), "52998224725")
        self.assertEqual(campo(r, "data_nascimento"), "1990-04-12")
        self.assertEqual(campo(r, "numero_documento"), "04512345678")
        self.assertEqual(r["campos"]["numero_documento"]["tipo_numero"], "REGISTRO_CNH")
        self.assertFalse(r["precisa_revisao"], r["motivos"])

    def test_cnh_nova_data_local_e_uf_na_mesma_linha(self):
        linhas = [
            "CARTEIRA NACIONAL DE HABILITAÇÃO",
            "NOME E SOBRENOME",
            "JOÃO PEDRO ALMEIDA LIMA",
            "DATA, LOCAL E UF DE NASCIMENTO",
            "03/09/1985, CURITIBA, PR",
            "CPF",
            "111.444.777-35",
            "Nº REGISTRO 98765432100",
            "VALIDADE 20/01/2031",
        ]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(r["tipo_documento"], "CNH")
        self.assertEqual(campo(r, "nome"), "JOÃO PEDRO ALMEIDA LIMA")
        self.assertEqual(campo(r, "data_nascimento"), "1985-09-03")
        self.assertEqual(campo(r, "cpf"), "11144477735")
        self.assertEqual(campo(r, "numero_documento"), "98765432100")
        self.assertFalse(r["precisa_revisao"], r["motivos"])

    def test_rg_com_rotulo_acima_do_valor_e_filiacao(self):
        linhas = [
            "SECRETARIA DE SEGURANÇA PÚBLICA",
            "CARTEIRA DE IDENTIDADE",
            "REGISTRO GERAL",
            "23.456.789-X",
            "NOME",
            "ANA BEATRIZ FERREIRA COSTA",
            "FILIAÇÃO",
            "CARLOS ALBERTO COSTA",
            "LUCIA FERREIRA COSTA",
            "DATA DE NASCIMENTO",
            "21/07/1992",
            "CPF 168.995.350-09",
        ]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(r["tipo_documento"], "RG")
        self.assertEqual(campo(r, "nome"), "ANA BEATRIZ FERREIRA COSTA")
        self.assertEqual(campo(r, "numero_documento"), "23.456.789-X")
        self.assertEqual(campo(r, "data_nascimento"), "1992-07-21")
        self.assertEqual(campo(r, "cpf"), "16899535009")
        self.assertFalse(r["precisa_revisao"], r["motivos"])

    def test_rg_de_outro_estado_com_rg_na_mesma_linha(self):
        linhas = [
            "GOVERNO DO ESTADO",
            "INSTITUTO DE IDENTIFICAÇÃO",
            "RG 34.567.890-1",
            "NOME / NAME PAULO HENRIQUE ROCHA",
            "DATA NASC. 15/02/1978",
            "NATURALIDADE: RECIFE - PE",
            "CPF: 935.411.347-80",
        ]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(r["tipo_documento"], "RG")
        self.assertEqual(campo(r, "nome"), "PAULO HENRIQUE ROCHA")
        self.assertEqual(campo(r, "numero_documento"), "34.567.890-1")
        self.assertEqual(campo(r, "data_nascimento"), "1978-02-15")
        self.assertEqual(campo(r, "cpf"), "93541134780")
        self.assertFalse(r["precisa_revisao"], r["motivos"])

    def test_cin_usa_cpf_como_numero_quando_nao_ha_rg(self):
        linhas = [
            "CARTEIRA DE IDENTIDADE NACIONAL",
            "NOME",
            "FERNANDA LIMA OLIVEIRA",
            "CPF",
            "529.982.247-25",
            "DATA DE NASCIMENTO",
            "08/11/2001",
        ]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(r["tipo_documento"], "CIN")
        self.assertEqual(campo(r, "numero_documento"), "52998224725")
        self.assertEqual(r["campos"]["numero_documento"]["tipo_numero"], "CPF")
        # número inferido do CPF: o recepcionista deve conferir
        self.assertTrue(r["precisa_revisao"])


class SaidasRuinsDeOcrTest(unittest.TestCase):
    """Erros reais de OCR em foto de celular: tudo deve ir para revisão, nada some em silêncio."""

    def test_sobrenome_partido_e_rotulos_perdidos_na_cnh(self):
        linhas = [
            "CARTEIRA NACIONAL DE HABILITAÇÃO",
            "NOME E SOBRE NOME",
            "JOÃO PEDRO ALMEIDA LIMA",
            "DATA, LOCAL É UF DE NASK IMENTO",
            "03/09/1985, CURITIBA, PR",
            "111.444.777-35 98765432101",
            "VALIDADE DATA DE EMISSÃO",
            "20/01/2031 21/01/2021",
        ]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(campo(r, "nome"), "JOÃO PEDRO ALMEIDA LIMA")
        self.assertEqual(campo(r, "data_nascimento"), "1985-09-03")
        self.assertEqual(r["campos"]["data_nascimento"]["origem"], "rotulo")
        self.assertEqual(campo(r, "cpf"), "11144477735")
        self.assertEqual(campo(r, "numero_documento"), "98765432101")
        self.assertEqual(r["campos"]["numero_documento"]["origem"], "inferido")
        self.assertTrue(r["precisa_revisao"])

    def test_rg_com_espaco_no_meio_e_sem_rotulo(self):
        linhas = [
            "CARTEIRA DE IDENTIDADE",
            "REPUBLICA FEDERATIVA MODELO GENÉRICO €",
            "34.567 .890-1",
            "ANA BEATRIZ FERREIRA COSTA",
            "DATA DE NASC IMENTO pf",
            "21/07/1992 168.995.350-09",
        ]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(campo(r, "numero_documento"), "34.567.890-1")
        self.assertEqual(campo(r, "nome"), "ANA BEATRIZ FERREIRA COSTA")
        self.assertEqual(campo(r, "data_nascimento"), "1992-07-21")
        self.assertTrue(r["precisa_revisao"])


class RobustezTest(unittest.TestCase):
    def test_letra_o_no_lugar_de_zero_no_cpf(self):
        linhas = ["CARTEIRA DE IDENTIDADE", "CPF 168.995.350-O9"]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(campo(r, "cpf"), "16899535009")

    def test_letra_irreconhecivel_no_cpf_vai_para_revisao(self):
        linhas = ["CARTEIRA DE IDENTIDADE", "CPF 529.982.247-2X"]
        r = extrator.extrair(linhas, HOJE)
        self.assertIsNone(campo(r, "cpf"))
        self.assertTrue(r["precisa_revisao"])

    def test_letra_o_e_i_viram_digitos(self):
        linhas = ["CPF 111.444.777-35".replace("1", "I", 1)]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(campo(r, "cpf"), "11144477735")

    def test_nascimento_inferido_pela_data_mais_antiga(self):
        linhas = [
            "CARTEIRA NACIONAL DE HABILITAÇÃO",
            "MARCOS VINICIUS TEIXEIRA",
            "VALIDADE 10/05/2030",
            "05/03/1988",
            "15/06/2010",
        ]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(campo(r, "data_nascimento"), "1988-03-05")
        self.assertEqual(r["campos"]["data_nascimento"]["origem"], "inferido")
        self.assertTrue(r["precisa_revisao"])

    def test_ignora_datas_impossiveis_e_futuras(self):
        linhas = ["DATA NASCIMENTO 31/02/1990", "VALIDADE 10/05/2040"]
        r = extrator.extrair(linhas, HOJE)
        self.assertIsNone(campo(r, "data_nascimento"))

    def test_numero_de_registro_da_cnh_nao_vira_cpf(self):
        linhas = ["CARTEIRA NACIONAL DE HABILITAÇÃO", "Nº REGISTRO 52998224725"]
        r = extrator.extrair(linhas, HOJE)
        self.assertIsNone(campo(r, "cpf"))
        self.assertEqual(campo(r, "numero_documento"), "52998224725")

    def test_rg_sem_digito_final_e_sem_rotulo(self):
        # Vários estados imprimem o RG como 12.345.678 (sem o dígito). O OCR às vezes perde o rótulo.
        linhas = ["CARTEIRA DE IDENTIDADE", "ANA CLARA MENDES", "12.345.678", "04/03/1991", "CPF 529.982.247-25"]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(campo(r, "numero_documento"), "12.345.678")
        self.assertEqual(campo(r, "cpf"), "52998224725")

    def test_rg_sem_digito_nao_confunde_cpf_nem_data(self):
        linhas = ["CARTEIRA DE IDENTIDADE", "ANA CLARA MENDES", "04/03/1991", "529.982.247-25"]
        r = extrator.extrair(linhas, HOJE)
        self.assertIsNone(campo(r, "numero_documento"))

    def test_rg_com_digito_continua_inteiro(self):
        linhas = ["CARTEIRA DE IDENTIDADE", "ANA CLARA MENDES", "12.345.678-9", "CPF 529.982.247-25"]
        self.assertEqual(campo(extrator.extrair(linhas, HOJE), "numero_documento"), "12.345.678-9")

    def test_rotulo_nome_mal_lido_nao_vira_parte_do_nome(self):
        # OCR de foto leu "NOME" como "NOMI" na mesma linha do nome.
        for rotulo in ("NOMI", "NOMF", "N0ME", "NOME"):
            linhas = ["ESTADO DE PERNAMBUCO", f"{rotulo} Ana Clara Mendes da Silva", "FILIACAO", "Maria Mendes",
                      "DATA NASCIMENTO 30/10/2004", "REGISTRO GERAL 11.400.758"]
            r = extrator.extrair(linhas, HOJE)
            self.assertEqual(campo(r, "nome"), "ANA CLARA MENDES DA SILVA", rotulo)

    def test_nome_comecando_com_nomi_de_verdade_nao_e_cortado(self):
        linhas = ["CARTEIRA DE IDENTIDADE", "NOME", "NOMINDA SILVA SANTOS", "CPF 529.982.247-25"]
        self.assertEqual(campo(extrator.extrair(linhas, HOJE), "nome"), "NOMINDA SILVA SANTOS")

    def test_texto_vazio_pede_revisao_sem_quebrar(self):
        r = extrator.extrair([], HOJE)
        self.assertEqual(r["tipo_documento"], "DESCONHECIDO")
        self.assertTrue(r["precisa_revisao"])
        for nome in extrator.CAMPOS:
            self.assertIsNone(campo(r, nome))

    def test_corpo_para_a_api(self):
        linhas = ["CARTEIRA DE IDENTIDADE NACIONAL", "NOME", "FERNANDA LIMA OLIVEIRA",
                  "CPF 529.982.247-25", "DATA DE NASCIMENTO 08/11/2001", "REGISTRO GERAL 45.678.901-2"]
        corpo = extrator.para_api(extrator.extrair(linhas, HOJE))
        self.assertEqual(corpo, {
            "fullName": "FERNANDA LIMA OLIVEIRA",
            "cpf": "52998224725",
            "dateOfBirth": "2001-11-08",
            "documentType": "RG",
            "documentNumber": "45.678.901-2",
        })


class CabecalhoMalLidoTest(unittest.TestCase):
    """O OCR às vezes lê o cabeçalho com letras trocadas; ele nunca pode virar o nome do hóspede."""

    CABECALHOS = [
        "REPUBLICA FEDERATIVA DO BRASIL",
        "REPUBUCA FEDERAIIVA DO BRASII",       # letras trocadas
        "REPUBIICA FEDERATIVA D0 BRASIL",
        "REPUBLICAFEDERATIVA DO BRASIL",       # palavras coladas
        "REPUBLICA FEDERATIVADO BRASIL",
        "ESTAD0 DE SAO PAULO",
        "SECRETARIA DA SEGURANCA PUBUCA",
        "POLICIA CIVIL DO ESTADO",
        "INSTITUTO DE IDENTIFICACAO",
        "CARTEIRA DE IDENTIOADE",
        "GOVERNO DO ESTADO DE MINAS",
    ]

    def test_cabecalho_nao_vira_nome(self):
        for linha in self.CABECALHOS:
            self.assertIsNone(extrator._achar_nome([linha]), linha)

    def test_nome_so_no_verso_com_rotulo_perdido_ganha_do_cabecalho_da_frente(self):
        # Frente e verso lidos juntos (frente em cima): o rótulo NOME não saiu, mas o nome está no verso.
        linhas = [
            "REPUBUCA FEDERAIIVA DO BRASII",
            "REGISTRO GERAL 12.345.678-9 DATA DE EXPEDICAO 10/05/2015",
            "SECRETARIA DA SEGURANCA PUBUCA",
            "MARIA APARECIDA DOS SANTOS",
            "FILIACAO",
            "JOSE CARLOS DOS SANTOS",
            "ANA MARIA DOS SANTOS",
            "DATA DE NASCIMENTO 12/04/1990",
            "CPF 529.982.247-25",
        ]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(campo(r, "nome"), "MARIA APARECIDA DOS SANTOS")
        self.assertTrue(r["precisa_revisao"])  # inferido: a recepção confere

    def test_sem_rotulo_o_nome_e_o_que_vem_antes_da_filiacao(self):
        linhas = ["JOSE CARLOS DOS SANTOS", "MARIA APARECIDA DOS SANTOS", "FILIACAO", "PEDRO ALVES LIMA", "LUCIA ALVES LIMA"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "MARIA APARECIDA DOS SANTOS")

    def test_duas_linhas_possiveis_e_nenhuma_pista_nao_chuta(self):
        # Sem rótulo, sem FILIAÇÃO e sem enfeite não há como saber qual é o nome: o hóspede digita.
        self.assertIsNone(extrator._achar_nome(["LUCAS PEREIRA ROCHA", "ANA PEREIRA ROCHA"]))

    def test_uma_unica_linha_possivel_e_aceita_como_inferida(self):
        self.assertEqual(extrator._achar_nome(["LUCAS PEREIRA ROCHA"]), {"valor": "LUCAS PEREIRA ROCHA", "origem": "inferido"})

    def test_nomes_parecidos_com_palavras_de_cabecalho_nao_sao_barrados(self):
        for nome in ("GERALDO LUCAS SOUZA", "MARIA ESTEVAO DA COSTA", "FILIPE ANTONIO RAMOS", "CARLOS FEDERICO MENDES"):
            self.assertEqual(extrator._achar_nome([nome])["valor"], nome, nome)

    def test_nome_com_rotulo_continua_valendo_mesmo_com_cabecalho_mal_lido_antes(self):
        linhas = ["REPUBUCA FEDERAIIVA DO BRASII", "NOME", "JOAO PEDRO ALMEIDA LIMA", "FILIACAO"]
        r = extrator._achar_nome(linhas)
        self.assertEqual(r, {"valor": "JOAO PEDRO ALMEIDA LIMA", "origem": "rotulo"})


# Frente e verso do RG de Pernambuco lidos juntos (frente em cima). O nome só aparece no verso, impresso entre
# << >>, e o cabeçalho da frente saiu irreconhecível: foi o que o totem mostrou como "nome" (e marcou "Lido").
RG_PERNAMBUCO = [
    "DEPUBUCA TEDERAIVADO BNASN",
    "SECRETARIA DE DEFESA SOCIAL",
    "REGISTRO GERAL 8.123.456 DATA DE EXPEDICAO 10/05/2015",
    "<< EDUARDO BATISTA SILVA >>",
    "FILIACAO",
    "<< ELIAS SOUSA SILVA >>",
    "<< EDIVANI DE MOURA BATISTA >>",
    "NATURALIDADE RECIFE PE",
    "DATA DE NASCIMENTO 17/08/2005",
    "CPF 100.537.714-60",
    "Eduardo Batista Silva",
]


class NomeCriticoTest(unittest.TestCase):
    """O nome só é aceito sem rótulo quando há pista real; lixo de cabeçalho nunca vale como nome."""

    def test_rg_de_pernambuco_pega_o_nome_do_verso_e_nao_o_cabecalho(self):
        r = extrator.extrair(RG_PERNAMBUCO, HOJE)
        self.assertEqual(campo(r, "nome"), "EDUARDO BATISTA SILVA")
        self.assertEqual(r["campos"]["nome"]["origem"], "inferido")
        self.assertIn("nome inferido sem rótulo", r["motivos"])  # o totem mostra "Confira"

    def test_o_nome_nao_leva_os_enfeites(self):
        for decorada in ("<< EDUARDO BATISTA SILVA >>", "« EDUARDO BATISTA SILVA »", "KK EDUARDO BATISTA SILVA KK",
                         "<EDUARDO BATISTA SILVA>", "|| EDUARDO BATISTA SILVA ||"):
            self.assertEqual(extrator._limpar_nome(decorada), "EDUARDO BATISTA SILVA", decorada)
            self.assertTrue(extrator._parece_nome(decorada), decorada)

    def test_funciona_mesmo_que_o_rotulo_filiacao_ou_a_assinatura_nao_tenham_sido_lidos(self):
        sem_filiacao = [l for l in RG_PERNAMBUCO if l != "FILIACAO"]
        sem_assinatura = RG_PERNAMBUCO[:-1]
        sem_os_dois = [l for l in sem_assinatura if l != "FILIACAO"]
        for linhas in (sem_filiacao, sem_assinatura, sem_os_dois):
            self.assertEqual(extrator._achar_nome(linhas)["valor"], "EDUARDO BATISTA SILVA")

    def test_enfeite_lido_como_simbolo_diferente(self):
        linhas = ["DEPUBUCA TEDERAIVADO BNASN", "« EDUARDO BATISTA SILVA »", "FILIACAO",
                  "KK ELIAS SOUSA SILVA KK", "<< EDIVANI DE MOURA BATISTA >>"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "EDUARDO BATISTA SILVA")

    def test_pai_e_mae_nunca_viram_o_nome(self):
        linhas = ["FILIACAO", "<< ELIAS SOUSA SILVA >>", "<< EDIVANI DE MOURA BATISTA >>"]
        # Só restam as linhas dos pais, sem nada que diga qual é o hóspede: melhor deixar em branco.
        self.assertIsNone(extrator._achar_nome(linhas))
        self.assertIsNone(extrator._achar_nome(linhas[:2]))  # só um dos pais legível

    def test_nome_impresso_depois_dos_pais_tambem_e_achado(self):
        linhas = ["FILIACAO", "<< ELIAS SOUSA SILVA >>", "<< EDIVANI DE MOURA BATISTA >>", "<< EDUARDO BATISTA SILVA >>"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "EDUARDO BATISTA SILVA")

    def test_cabecalho_estragado_sozinho_fica_sem_nome(self):
        for linha in ("DEPUBUCA TEDERAIVADO BNASN", "REPURLJO FEDERATIVA DO BRASII", "NEPUBLICA FEDERATIVA DO BRAS1L",
                      "SECRETARIA DE DEFESA SOCIAL", "SECRETARIA DE DEFESA SOCIAI", "INSTITUTO DE IDENTIFICACAO",
                      "CARTEIRA DE IDENTIDADE NACIONAL", "FEDERAL DO BRASIL", "LOCAL DE NASCIMENTO", "DATA DE NASCIMENTO",
                      "REGISTRO GERAL", "ASSINATURA DO PORTADOR"):
            self.assertFalse(extrator._parece_nome(linha), linha)
            self.assertIsNone(extrator._achar_nome([linha]), linha)

    def test_pista_real_ganha_do_cabecalho_que_escapou_do_filtro(self):
        # Mesmo que alguma linha estragada passe por "nome", o nome com pista (enfeite / antes da FILIAÇÃO) vence.
        lixo = "BQRIHLIA OEDQTIVA XO PLAZIL"
        self.assertTrue(extrator._parece_nome(lixo))  # escapou do filtro de cabeçalho
        linhas = [lixo, "<< EDUARDO BATISTA SILVA >>", "FILIACAO", "<< ELIAS SOUSA SILVA >>"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "EDUARDO BATISTA SILVA")
        linhas = [lixo, "MARIA APARECIDA DOS SANTOS", "FILIACAO", "PEDRO ALVES LIMA"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "MARIA APARECIDA DOS SANTOS")

    def test_cabecalho_mal_lido_empatado_com_o_nome_perde_para_a_linha_limpa(self):
        # Leitura real de um RG de Pernambuco (dados pessoais trocados por fictícios): o rótulo NOME saiu como "nco" e FILIAÇÃO
        # não foi lida. O cabeçalho estragado (linha 4) e o nome (linha 5) empatavam e o cabeçalho ganhava por vir primeiro.
        linhas = [
            "aepublica FedeaaA 7 ",
            "ESTADO DE Pernambuco",
            "SecretaaiA De Defesa Social",
            "PoUCIA Civil De Peanambuco Puntuto de DennacacAO Tavanes Bual",
            "Marcelo Antonio da Costa Ribeiro",
            "nco",
            "Renato Alves Ribeiro",
            "Sandra Maria 0a Costa",
            "AAUAALDADL Surubim Pe",
            "12/03/1998 Sosipe",
            "Aiuriroaaal 11.400.758 Daiadl Upldicao 16/04/2020",
            "U 52998224725 DNi",
        ]
        achado = extrator._achar_nome(linhas)
        self.assertEqual(achado["valor"], "MARCELO ANTONIO DA COSTA RIBEIRO")
        self.assertEqual(achado["origem"], "inferido")  # sem rótulo, segue como palpite para o hóspede conferir

    def test_empate_entre_linhas_limpas_continua_ficando_com_a_primeira(self):
        linhas = ["MARIA APARECIDA DOS SANTOS", "JOSE CARLOS PEREIRA", "ANA LUCIA ROCHA"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "MARIA APARECIDA DOS SANTOS")

    def test_sem_pista_e_com_lixo_junto_nao_chuta(self):
        lixo = "BQRIHLIA OEDQTIVA XO PLAZIL"
        self.assertIsNone(extrator._achar_nome([lixo, "MARIA APARECIDA DOS SANTOS"]))

    def test_nome_repetido_no_documento_ganha_dos_demais(self):
        linhas = ["JOSE CARLOS DOS SANTOS", "MARIA APARECIDA DOS SANTOS", "Maria Aparecida dos Santos"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "MARIA APARECIDA DOS SANTOS")

    def test_sobrenomes_que_sao_palavras_de_cabecalho_continuam_valendo(self):
        for nome in ("MARIA DO NASCIMENTO", "EDSON ARANTES DO NASCIMENTO", "TEREZINHA DE JESUS BRASIL",
                     "SEBASTIANA DOS REIS NASCIMENTO", "ANA PATRICIA DOS BRASIL NASCIMENTO"):
            self.assertTrue(extrator._parece_nome(nome), nome)
            self.assertEqual(extrator._achar_nome(["NOME", nome])["valor"], nome, nome)

    def test_nomes_de_verdade_nao_sao_recusados(self):
        for nome in ("GERALDO LUCAS SOUZA", "ELISABETH SCHMIDT", "ROBERTO LI", "KIM YU SANTOS", "JOSE FEDERAL DE SOUSA",
                     "FRANCISCO DAS CHAGAS OLIVEIRA", "WELLINGTON PEREIRA ALMEIDA", "NATALIA FERREIRA ALMEIDA",
                     "FEDERICO MOREIRA MENDES", "ESTEVAO DANTAS REIS", "RITA DE CASSIA ALVES", "JOAO D'AVILA LIMA"):
            self.assertTrue(extrator._parece_nome(nome), nome)
            self.assertTrue(extrator._parece_nome(f"<< {nome} >>"), nome)

    def test_texto_embaralhado_nao_e_nome(self):
        for lixo in ("XKQ BRTZ WPLNK", "AAAA BBBB CCCC", "R F T G H J K", "MNBVC LKJHG"):
            self.assertFalse(extrator._parece_nome(lixo), lixo)


def nascimento(linhas):
    return extrator._achar_nascimento(linhas, HOJE)


class NascimentoNaoEExpedicaoTest(unittest.TestCase):
    """No verso do RG a data de expedição vem antes da de nascimento (e há ainda a data do registro na certidão).
    Só a data com rótulo de nascimento vale; sem rótulo, a de expedição nunca pode ser escolhida."""

    EXPEDICAO = ["REGISTRO GERAL DATA DE EXPEDICAO", "11.102.602 05/09/2019"]
    CERTIDAO = "<< CN: 36.935 L.A34 F.160V CART. SURUBIM-PE 28.08.2005 >>"

    def test_rotulos_numa_linha_e_valores_na_de_baixo(self):
        linhas = self.EXPEDICAO + ["<< EDUARDO BATISTA SILVA >>", "NATURALIDADE DATA DE NASCIMENTO", "SURUBIM-PE 17/08/2005", self.CERTIDAO]
        self.assertEqual(nascimento(linhas), {"valor": "2005-08-17", "origem": "rotulo"})

    def test_rotulo_do_nascimento_perdido_ainda_acha_a_data_e_pede_confira(self):
        linhas = self.EXPEDICAO + ["<< EDUARDO BATISTA SILVA >>", "NATURALIDADE", "SURUBIM-PE 17/08/2005", self.CERTIDAO]
        self.assertEqual(nascimento(linhas), {"valor": "2005-08-17", "origem": "inferido"})

    def test_rotulo_da_expedicao_tambem_perdido(self):
        linhas = ["11.102.602 05/09/2019", "<< EDUARDO BATISTA SILVA >>", "SURUBIM-PE 17/08/2005",
                  "<< CH: 36.935 L.A34 F.160V CART. SURUBIM-PE 28.08.2005 >>"]
        self.assertEqual(nascimento(linhas), {"valor": "2005-08-17", "origem": "inferido"})

    def test_so_a_data_de_expedicao_legivel_deixa_o_nascimento_em_branco(self):
        for linhas in (self.EXPEDICAO + ["<< EDUARDO BATISTA SILVA >>"],            # com o rótulo
                       ["11.102.602 05/09/2019", "<< EDUARDO BATISTA SILVA >>"],     # sem o rótulo, na linha do número do RG
                       ["05/09/2019", "<< EDUARDO BATISTA SILVA >>"],                # solta: daria 7 anos de idade
                       ["REGISTRO GERAL 11.102.602 DATA DE EXPEDICAO 05/09/2019"]):
            self.assertIsNone(nascimento(linhas), linhas)

    def test_expedicao_e_nascimento_na_mesma_linha_em_qualquer_ordem(self):
        for linha in ("DATA DE EXPEDICAO 05/09/2019 DATA DE NASCIMENTO 17/08/2005",
                      "DATA DE NASCIMENTO 17/08/2005 DATA DE EXPEDICAO 05/09/2019"):
            self.assertEqual(nascimento([linha])["valor"], "2005-08-17", linha)

    def test_rotulos_lado_a_lado_casam_com_as_datas_pela_ordem(self):
        self.assertEqual(nascimento(["DATA DE EXPEDICAO DATA DE NASCIMENTO", "05/09/2019 17/08/2005"])["valor"], "2005-08-17")
        self.assertEqual(nascimento(["DATA DE NASCIMENTO DATA DE EXPEDICAO", "17/08/2005 05/09/2019"])["valor"], "2005-08-17")

    def test_rotulo_de_nascimento_sozinho_com_duas_datas_embaixo_fica_com_a_mais_antiga(self):
        self.assertEqual(nascimento(["DATA DE NASCIMENTO", "05/09/2019 17/08/2005"])["valor"], "2005-08-17")

    def test_data_da_certidao_de_origem_nao_e_o_nascimento(self):
        self.assertIsNone(nascimento([self.CERTIDAO]))

    def test_cnh_validade_emissao_e_primeira_habilitacao_nao_sao_o_nascimento(self):
        linhas = ["VALIDADE DATA DE EMISSAO", "20/01/2031 21/01/2021", "1A HABILITACAO 12/03/2005"]
        self.assertIsNone(nascimento(linhas))

    def test_rg_pernambuco_completo_pelo_extrair(self):
        linhas = RG_PERNAMBUCO[:2] + ["REGISTRO GERAL DATA DE EXPEDICAO", "11.102.602 05/09/2019"] + RG_PERNAMBUCO[3:8] + \
                 ["NATURALIDADE DATA DE NASCIMENTO", "SURUBIM-PE 17/08/2005", "<< CN: 36.935 L.A34 F.160V CART. SURUBIM-PE 28.08.2005 >>",
                  "CPF 100.537.714-60", "Eduardo Batista Silva"]
        r = extrator.extrair(linhas, date(2026, 12, 4))
        self.assertEqual(campo(r, "nome"), "EDUARDO BATISTA SILVA")
        self.assertEqual(campo(r, "data_nascimento"), "2005-08-17")
        self.assertEqual(r["campos"]["data_nascimento"]["origem"], "rotulo")
        self.assertEqual(campo(r, "cpf"), "10053771460")


class LeituraRealDoTesseractTest(unittest.TestCase):
    """Linhas como o Tesseract de verdade devolveu para documentos fictícios fotografados (ou muito parecidas)."""

    # CNH nova: CPF e Nº REGISTRO lado a lado, na mesma linha de baixo. O OCR leu o rótulo CPF como "PI".
    CNH_NOVA = ["CARTEIRA NACIONAL DE HABILITAÇÃO", "MODELO GENERICO B", "NOME E SOBRENOME", "JOÃO PEDRO ALMEIDA LIMA",
                "DATA, LOCAL E UF DE NASCIMENTO", "03/09/1985, CURITIBA, PR", "PI Nº REGISTRO",
                "111.444.777-35 98765432101", "VALIDADE DATA DE EMISSÃO", "20/01/2031 21/01/2021"]

    def test_cpf_e_registro_lado_a_lado_na_cnh_nova(self):
        r = extrator.extrair(self.CNH_NOVA, HOJE)
        self.assertEqual(campo(r, "cpf"), "11144477735")
        self.assertEqual(campo(r, "numero_documento"), "98765432101")
        self.assertEqual(campo(r, "nome"), "JOÃO PEDRO ALMEIDA LIMA")

    def test_mesmo_layout_com_o_rotulo_cpf_lido_certo(self):
        linhas = [l.replace("PI Nº", "CPF Nº") for l in self.CNH_NOVA]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual((campo(r, "cpf"), campo(r, "numero_documento")), ("11144477735", "98765432101"))

    def test_so_o_registro_embaixo_de_n_registro_continua_nao_sendo_cpf(self):
        linhas = ["CPF DATA NASCIMENTO", "529.982.247-25 12/04/1990", "N REGISTRO VALIDADE", "04512345678 10/05/2030"]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(campo(r, "cpf"), "52998224725")
        self.assertEqual(campo(r, "numero_documento"), "04512345678")

    def test_cpf_com_um_digito_trocado_e_corrigido_pelos_digitos_verificadores_e_vira_palpite(self):
        # O OCR leu o 8 de 925.899.139-74 como 6.
        r = extrator.extrair(["CPF 925.699.139-74"], HOJE)
        self.assertEqual(campo(r, "cpf"), "92589913974")
        self.assertEqual(r["campos"]["cpf"]["origem"], "inferido")
        self.assertTrue(r["campos"]["cpf"]["valido"])

    def test_cpf_com_digito_errado_sem_correcao_unica_continua_aparecendo_para_conferir(self):
        r = extrator.extrair(["CPF 291.417.776-31"], HOJE)  # nenhuma troca de um dígito por outro parecido fecha
        self.assertEqual(campo(r, "cpf"), "29141777631")
        self.assertFalse(r["campos"]["cpf"]["valido"])
        self.assertIn("CPF com dígitos verificadores inválidos", r["motivos"])

    def test_nascimento_sem_as_barras_so_vale_sozinho_na_linha_e_como_palpite(self):
        r = extrator.extrair(["DATA DE MASC NTO", "27101979"], date(2026, 12, 4))
        self.assertEqual(campo(r, "data_nascimento"), "1979-10-27")
        self.assertEqual(r["campos"]["data_nascimento"]["origem"], "inferido")
        self.assertIsNone(extrator.extrair(["REGISTRO GERAL", "27101979"], date(2026, 12, 4))["campos"]["data_nascimento"]["valor"])

    def test_numero_da_cnh_com_dez_digitos_vira_palpite(self):
        r = extrator.extrair(["CARTEIRA NACIONAL DE HABILITACAO", "REGISTRO 0119803649", "VALIDADE 12/02/2034"], HOJE)
        self.assertEqual(r["campos"]["numero_documento"]["origem"], "inferido")
        r = extrator.extrair(["CARTEIRA NACIONAL DE HABILITACAO", "REGISTRO 01198036494", "VALIDADE 12/02/2034"], HOJE)
        self.assertEqual(r["campos"]["numero_documento"]["origem"], "rotulo")

    def test_rg_com_grupos_fora_do_formato_vira_palpite(self):
        r = extrator.extrair(["REGISTRO GERAL", "50.88.553"], HOJE)
        self.assertEqual(r["campos"]["numero_documento"]["origem"], "inferido")
        r = extrator.extrair(["REGISTRO GERAL", "50.898.553"], HOJE)
        self.assertEqual(r["campos"]["numero_documento"]["origem"], "rotulo")


class NomeComOcrRuimTest(unittest.TestCase):
    def test_rotulo_de_data_estragado_nao_e_nome_mas_sobrenome_nascimento_e(self):
        for lixo in ("DAIA DE NASCIMENTO", "OATA DE NASCIMENTO", "ATA DE NASCIMENTO", "OAIA NASCIMENTO", "DA7A DE NASCIMENTO",
                     "DATADE N SCIMENTO", "DATA, LOCAL E UF DE NASCIMENTO", "DAIA, LOGAL E UF DE NASCINENTO", "ATA EMERSSAO"):
            self.assertFalse(extrator._parece_nome(lixo), lixo)
        for nome in ("DAVI NASCIMENTO", "MARIA DO NASCIMENTO", "JOSE MATA NASCIMENTO", "JOAO WILLIAN NASCIMENTO", "DANI DE NASCIMENTO"):
            self.assertTrue(extrator._parece_nome(nome), nome)

    def test_cidade_com_estado_nao_e_nome_mesmo_depois_de_tirar_os_enfeites(self):
        for linha in ("11/10/1971, BELO HORIZONTE MG", "21/08/1976. SAO PAULO SP", "BELO HORIZONTE MG", "CURITIBA PR"):
            self.assertFalse(extrator._eh_candidata(linha), linha)

    def test_nome_colado_ao_rotulo_da_coluna_do_lado_e_cortado(self):
        for linhas, esperado in ((["NOME", "FELIPE DE NUNES BRASIL IDENTIDADE"], "FELIPE DE NUNES BRASIL"),
                                 (["NOME E SOBRENOME", "RAFAEL LEONARDO MOURA DATA, LOCAL E UF DE NASCIMENTO"], "RAFAEL LEONARDO MOURA"),
                                 (["NOME", "FERNANDA PEREIRA GOMES D4TA DE NASCIMENTO"], "FERNANDA PEREIRA GOMES"),
                                 (["NOME GABRIEL RAMOS FILIACAO RAIMUNDO DANTAS"], "GABRIEL RAMOS"),
                                 (["NOME ALINE DA MOURA ALVES FIL ACAO HELENA D MACHADO LOPES"], "ALINE DA MOURA ALVES")):
            achado = extrator._achar_nome(linhas)
            self.assertEqual(achado["valor"], esperado, linhas)
            self.assertEqual(achado["origem"], "rotulo", linhas)

    def test_rotulo_nome_e_sobrenome_estragado_na_mesma_linha_do_nome(self):
        self.assertEqual(extrator._achar_nome(["NOMC ESOBRENOME JOSE ALINE COSTA SANTANA"])["valor"], "JOSE ALINE COSTA SANTANA")
        self.assertEqual(extrator._achar_nome(["NOME E SOBKENOME", "RENATA DIAS"])["valor"], "RENATA DIAS")

    def test_sobra_do_rotulo_nao_vira_nome_e_a_linha_de_baixo_vale(self):
        self.assertEqual(extrator._achar_nome(["NOME E OBA NOM", "LEONARDO GONCALVES ROCHA"])["valor"], "LEONARDO GONCALVES ROCHA")

    def test_filiacao_lida_de_varios_jeitos_separa_os_pais_do_hospede(self):
        for filiacao in ("FILIACAO", "FRACAO", "FRIACAO", "PRIACAO", "FUIACAO", "FUJAÇAO", "FIL|ACAO", "FILIAC4O", "TUIACAO"):
            linhas = ["Mor mar", "ELIAS MACHADO RAMOS", "A)", filiacao, "ELIAS SILVA MENDES", "GEMA TIANA SANTOS"]
            self.assertEqual(extrator._achar_nome(linhas)["valor"], "ELIAS MACHADO RAMOS", filiacao)

    def test_habilitacao_estragada_nao_e_filiacao(self):
        for lixo in ("MAB ITACAO", "MALITACÃO", "ITACAO", "HABILITACAO", "EXPEDICAO"):
            self.assertIsNone(extrator._linha_da_filiacao([lixo]), lixo)

    def test_nome_logo_depois_do_rotulo_nome_estragado_ganha_dos_pais_sem_filiacao_lida(self):
        linhas = ["meat (SOMA NORA", "ONE BRUNA DE CARVALHO ALMEIDA", "DATA, LOCAL E UF DE NASCIMENTO", "FUJAÇAO",
                  "LETICIA VITOR COSTA SOUSA", "PEDRO NATALIA SOUSA SOARES"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "ONE BRUNA DE CARVALHO ALMEIDA")

    def test_primeira_de_tres_linhas_seguidas_e_o_nome_quando_a_filiacao_se_perdeu(self):
        linhas = ["Mor mar", "ELIAS MACHADO RAMOS", "ELIAS SILVA", "GEMAS TIANA SANTOS"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "ELIAS MACHADO RAMOS")

    def test_linha_com_minusculas_embaralhadas_perde_para_a_linha_limpa(self):
        linhas = ["meat (SOMA NORA", "TIAGO ISABELLE RIBEIRO GONCALVES"]
        self.assertEqual(extrator._achar_nome(linhas)["valor"], "TIAGO ISABELLE RIBEIRO GONCALVES")
        self.assertIsNone(extrator._achar_nome(["MARIANA AM TORTO sam"]))

    def test_uma_letra_solta_passa_mas_duas_nao(self):
        for nome in ("VANESSA SANTOS SOARE S", "JOAO P SILVA", "MARIA J SANTOS"):
            self.assertTrue(extrator._parece_nome(nome), nome)
        self.assertFalse(extrator._parece_nome("A HABIL TACAO"))
        self.assertFalse(extrator._parece_nome("A B CARLOS SOUZA"))

    def test_nome_do_rotulo_com_pedacos_de_uma_ou_duas_letras_vira_palpite(self):
        achado = extrator._achar_nome(["NOME GH RAL DO MASC NTO MARQUE"])
        self.assertEqual(achado["origem"], "inferido")
        achado = extrator._achar_nome(["NOME MARIA DA SILVA JR"])
        self.assertEqual(achado["origem"], "rotulo")

    def test_nome_colado_sem_espacos_so_vale_embaixo_do_rotulo_e_como_palpite(self):
        achado = extrator._achar_nome(["NOME", "PEDROMOREIRA", "FILIACAO"])
        self.assertEqual((achado["valor"], achado["origem"]), ("PEDROMOREIRA", "inferido"))
        self.assertIsNone(extrator._achar_nome(["PEDROMOREIRA"]))


class CabecalhoDeEstadoTest(unittest.TestCase):
    """O cabeçalho dos RGs e das CNHs (república, estado, secretaria, polícia, instituto) nunca é o nome da pessoa.

    Caso real: no RG de Pernambuco a linha POLÍCIA CIVIL DE PERNAMBUCO foi lida como o nome. O cabeçalho dele tem
    INSTITUTO DE IDENTIFICAÇÃO, que o OCR estraga em FIGAÇÃO/FICAÇÃO (parecidas com FILIAÇÃO): o extrator achava que a
    FILIAÇÃO começava ali e jogava o nome de verdade para a conta do pai. Todos os dados abaixo são fictícios."""

    NOME = "MARCOS ANTONIO DA SILVA SANTOS"
    CABECALHOS = {
        "PE": ["REPÚBLICA FEDERATIVA DO BRASIL", "ESTADO DE PERNAMBUCO", "SECRETARIA DE DEFESA SOCIAL",
               "POLÍCIA CIVIL DE PERNAMBUCO", "INSTITUTO DE IDENTIFICAÇÃO TAVARES BURIL"],
        "SP": ["REPÚBLICA FEDERATIVA DO BRASIL", "ESTADO DE SÃO PAULO", "SECRETARIA DA SEGURANÇA PÚBLICA",
               "INSTITUTO DE IDENTIFICAÇÃO RICARDO GUMBLETON DAUNT"],
        "RJ": ["REPÚBLICA FEDERATIVA DO BRASIL", "ESTADO DO RIO DE JANEIRO", "SECRETARIA DE ESTADO DE SEGURANÇA",
               "INSTITUTO FÉLIX PACHECO", "DEPARTAMENTO GERAL DE POLÍCIA TÉCNICO-CIENTÍFICA"],
        "MG": ["REPÚBLICA FEDERATIVA DO BRASIL", "POLÍCIA CIVIL DE MINAS GERAIS", "INSTITUTO DE IDENTIFICAÇÃO"],
        "BA": ["REPÚBLICA FEDERATIVA DO BRASIL", "SECRETARIA DA SEGURANÇA PÚBLICA", "POLÍCIA CIVIL DO ESTADO DA BAHIA",
               "DEPARTAMENTO DE POLÍCIA TÉCNICA", "INSTITUTO DE IDENTIFICAÇÃO PEDRO MELLO"],
        "DF": ["REPÚBLICA FEDERATIVA DO BRASIL", "SECRETARIA DE SEGURANÇA PÚBLICA", "POLÍCIA CIVIL DO DISTRITO FEDERAL"],
        "RS": ["REPÚBLICA FEDERATIVA DO BRASIL", "SECRETARIA DA SEGURANÇA PÚBLICA", "INSTITUTO GERAL DE PERÍCIAS",
               "DEPARTAMENTO DE IDENTIFICAÇÃO"],
        "CE": ["REPÚBLICA FEDERATIVA DO BRASIL", "GOVERNO DO ESTADO DO CEARÁ",
               "SECRETARIA DA SEGURANÇA PÚBLICA E DEFESA SOCIAL", "PERÍCIA FORENSE DO ESTADO DO CEARÁ"],
        "CNH": ["REPÚBLICA FEDERATIVA DO BRASIL", "MINISTÉRIO DOS TRANSPORTES", "SECRETARIA NACIONAL DE TRÂNSITO",
                "CARTEIRA NACIONAL DE HABILITAÇÃO", "DRIVER LICENSE PERMISO DE CONDUCCIÓN"],
        "CIN": ["REPÚBLICA FEDERATIVA DO BRASIL", "CARTEIRA DE IDENTIDADE NACIONAL",
                "MINISTÉRIO DA GESTÃO E DA INOVAÇÃO EM SERVIÇOS PÚBLICOS"],
    }
    CORPO = ["NOME", "Marcos Antonio da Silva Santos", "FILIAÇÃO", "Jose Carlos Santos", "Maria das Dores da Silva",
             "NATURALIDADE Caruaru - PE", "DATA NASCIMENTO 12/03/1998", "ORGÃO EXPEDIDOR SDS/PE", "OBSERVAÇÃO",
             "ASSINATURA DO IDENTIFICADO", "CARTEIRA DE IDENTIDADE"]

    def nome(self, linhas):
        return campo(extrator.extrair(linhas, HOJE), "nome")

    def test_toda_linha_de_cabecalho_e_reconhecida_como_cabecalho(self):
        for modelo, linhas in self.CABECALHOS.items():
            for linha in linhas:
                with self.subTest(modelo=modelo, linha=linha):
                    self.assertTrue(extrator._eh_cabecalho(extrator._norm(linha)))

    def test_nome_certo_em_cada_modelo_com_e_sem_o_rotulo_nome(self):
        for modelo, cabecalho in self.CABECALHOS.items():
            for com_rotulo in (True, False):
                corpo = self.CORPO if com_rotulo else self.CORPO[1:]
                with self.subTest(modelo=modelo, com_rotulo=com_rotulo):
                    self.assertEqual(self.nome(cabecalho + corpo), self.NOME)

    def test_identificacao_estragada_nao_vira_filiacao(self):
        estragos = ["INSTITUTO DE IDENT FICAÇÃO TAVARES BURIL", "INSTITUTO DE 1DENT!FIGAÇÃO TAVARES BURIL",
                    "NSTITUTO DE IDENTFICACAO TAVARES BURIL", "INSTITUTO DE IDENT IFICAÇÃO"]
        for estrago in estragos:
            linhas = ["REPÚBLICA FEDERATIVA DO BRASIL", "ESTADO DE PERNAMBUCO", "POLÍCIA CIVIL DE PERNAMBUCO", estrago] \
                + self.CORPO[1:]
            with self.subTest(estrago=estrago):
                self.assertEqual(linhas[linhas.index("FILIAÇÃO")], "FILIAÇÃO")
                self.assertEqual(extrator._linha_da_filiacao(linhas), linhas.index("FILIAÇÃO"))
                self.assertEqual(self.nome(linhas), self.NOME)

    def test_a_policia_civil_de_pernambuco_nunca_e_o_nome_mesmo_estragada(self):
        estragos = ["POLÍCIA CIVIL DE PERNAMBUCO", "POIICIA CIVIL DE PERNAMBUCO", "POLÍCIACIVIL DE PERNAMBUCO",
                    "PDLÍCIA CIVIL OE PERNAMBUCO", "POLICIA GIVIL DE PERNAMBUCD", "FOLÍCIA CIVIL DE PERNAMBUCO",
                    "POLICIA CIVIL PERNAMBUCO", "POLÍCIA CIVIL DE PERNAMBUC0", "ESTADO DE PERNAMBUCO", "ESTADODE PERNAMBUCO"]
        for estrago in estragos:
            for corpo in (self.CORPO, self.CORPO[1:], [l for l in self.CORPO[1:] if l != "FILIAÇÃO"]):
                linhas = ["REPÚBLICA FEDERATIVA DO BRASIL", "SECRETARIA DE DEFESA SOCIAL", estrago,
                          "INSTITUTO DE IDENTIFICAÇÃO TAVARES BURIL"] + corpo
                with self.subTest(estrago=estrago, linhas_do_corpo=len(corpo)):
                    self.assertIn(self.nome(linhas), (self.NOME, None))  # na dúvida, vazio: o hóspede digita
        # E com tudo lido direito, o nome tem de vir:
        self.assertEqual(self.nome(self.CABECALHOS["PE"] + self.CORPO[1:]), self.NOME)

    def test_cabecalhos_estragados_de_todos_os_modelos_nunca_viram_nome(self):
        """Estraga os cabeçalhos como um OCR ruim estraga (letras trocadas, perdidas, palavras coladas), perde linhas do
        corpo e confere que o resultado é o nome certo ou vazio, nunca uma linha de cabeçalho."""
        import random
        trocas = {"I": "1l|!", "L": "I1", "O": "0QD", "C": "GO", "E": "FEC", "A": "4R", "S": "5", "U": "VO", "R": "P",
                  "P": "F", "N": "M", "M": "N", "T": "I", "D": "O", "B": "8", "V": "Y"}

        def estragar(texto, rng, intensidade):
            saida = []
            for letra in texto:
                sorteio = rng.random()
                if letra == " " and sorteio < intensidade * 0.5:
                    continue
                if sorteio < intensidade * 0.25 and letra.upper() in trocas:
                    saida.append(rng.choice(trocas[letra.upper()]))
                elif sorteio < intensidade * 0.40:
                    continue
                elif sorteio < intensidade * 0.5:
                    saida.append(letra.lower())
                else:
                    saida.append(letra)
            return "".join(saida)

        rng = random.Random(2026)
        certos = errados = 0
        for _ in range(100):
            for modelo, cabecalho in self.CABECALHOS.items():
                linhas = [estragar(l, rng, 0.3) if rng.random() < 0.85 else l for l in cabecalho]
                corpo = [l for i, l in enumerate(self.CORPO) if i == 1 or rng.random() >= 0.25]
                valor = self.nome(linhas + corpo)
                if valor == self.NOME:
                    certos += 1
                elif valor is not None:
                    errados += 1
                    self.fail(f"{modelo}: o nome saiu {valor!r} com as linhas {linhas + corpo}")
        self.assertGreater(certos, 850)  # a maioria sai certa, não só "vazia para não errar"

    def test_nomes_de_verdade_parecidos_com_estados_ou_cabecalhos_continuam_valendo(self):
        nomes = ["ESTEVAO DAS SANTOS", "PATRICIA PATRICIA DAS ABREU", "ANA PAULA PERNAMBUCO", "JOAO SERGIPE DA SILVA",
                 "CARLOS BAHIA DE SOUZA", "MARIA DO AMAZONAS SOUZA", "PATRICIA ALAGOAS LIMA", "LUCAS CEARA PEREIRA",
                 "ESTER DE ASSIS MORAIS", "ISABELA ESTADUAL MENDES".replace("ESTADUAL", "ESTEVES")]
        for nome in nomes:
            with self.subTest(nome=nome):
                self.assertEqual(self.nome(self.CABECALHOS["PE"] + ["NOME", nome] + self.CORPO[2:]), nome)

    def test_frases_com_estado_so_pegam_cabecalho(self):
        for linha in ["POLÍCIA CIVIL DE PERNAMBUCO", "ESTADO DE SERGIPE", "GOVERNO DO ESTADO DE MINAS GERAIS",
                      "SECRETARIA DE DEFESA SOCIAL DE ALAGOAS", "POLICIA CIVIL DO ESTADO DO AMAZONAS"]:
            with self.subTest(linha=linha):
                self.assertTrue(extrator._eh_cabecalho(extrator._norm(linha)))
        for linha in ["ESTEVAO DAS SANTOS", "ANA PAULA PERNAMBUCO", "ESTER SERGIPE PEREIRA", "DOMINGOS DO PRADO LIMA"]:
            with self.subTest(linha=linha):
                self.assertFalse(extrator._eh_cabecalho(extrator._norm(linha)))


class RotuloNomeEstragadoNaMesmaLinhaTest(unittest.TestCase):
    """Caso real: no RG de Pernambuco o rótulo NOME é pequeno e fica na mesma linha do nome (que vem em maiúsculas e
    minúsculas). O OCR lê tudo como uma linha só e o rótulo sai estragado (MOMG, UNV), então o nome aparecia como
    "MOMG WILLIAN ...". Os nomes abaixo são fictícios."""

    NOME = "MARCOS ANTONIO DA SILVA SANTOS"
    CABECALHO = ["REPÚBLICA FEDERATIVA DO BRASIL", "ESTADO DE PERNAMBUCO", "SECRETARIA DE DEFESA SOCIAL",
                 "POLÍCIA CIVIL DE PERNAMBUCO", "INSTITUTO DE IDENTIFICAÇÃO TAVARES BURIL"]
    CORPO = ["FILIAÇÃO", "Jose Carlos Santos", "Maria das Dores da Silva", "NATURALIDADE Caruaru - PE",
             "DATA NASCIMENTO 12/03/1998", "ORGÃO EXPEDIDOR SDS/PE", "OBSERVAÇÃO", "ASSINATURA DO IDENTIFICADO"]
    LIXOS = ["MOMG", "UNV", "Unv", "N0MG", "NONG", "MOMF", "HOMG", "WOMG", "UNW"]

    def extrair(self, linha_do_nome, corpo=None):
        return extrator.extrair(self.CABECALHO + [linha_do_nome] + (self.CORPO if corpo is None else corpo), HOJE)

    def test_rotulo_estragado_colado_no_nome_e_tirado(self):
        for lixo in self.LIXOS:
            with self.subTest(lixo=lixo):
                r = self.extrair(f"{lixo} Marcos Antonio da Silva Santos")
                self.assertEqual(campo(r, "nome"), self.NOME)
                self.assertEqual(r["campos"]["nome"]["origem"], "inferido")  # o hóspede ainda confere na tela

    def test_o_mesmo_com_o_nome_todo_em_maiusculas_e_o_lixo_no_comeco(self):
        for lixo in ("MOMG", "UNV", "N0MG"):
            with self.subTest(lixo=lixo):
                self.assertEqual(campo(self.extrair(f"{lixo} MARCOS ANTONIO DA SILVA SANTOS"), "nome"), self.NOME)

    def test_rotulo_estragado_tambem_sai_sem_a_filiacao_lida(self):
        for lixo in self.LIXOS:
            with self.subTest(lixo=lixo):
                r = self.extrair(f"{lixo} Marcos Antonio da Silva Santos", self.CORPO[1:])
                self.assertEqual(campo(r, "nome"), self.NOME)

    def test_nome_com_apenas_duas_palavras_perde_o_lixo_so_quando_o_estilo_denuncia(self):
        self.assertEqual(extrator._limpar_nome("MOMG Geraldo Freitas"), "GERALDO FREITAS")
        self.assertEqual(extrator._limpar_nome("N0MG Geraldo Freitas"), "GERALDO FREITAS")
        # Tudo em maiúsculas, duas palavras: não dá para saber se MOMG é lixo, fica como o OCR leu.
        self.assertEqual(extrator._limpar_nome("MOMG GERALDO FREITAS"), "MOMG GERALDO FREITAS")

    def test_nome_de_verdade_nunca_perde_a_primeira_palavra(self):
        nomes = ["ANA MARIA SILVA", "Ana Maria da Silva Santos", "ERICK SILVA", "Erick Silva Santos", "DAVID LUIZ DA SILVA",
                 "Davi Lima Souza", "Alan Santos", "Luiz Paulo Souza", "LUIZ PAULO SOUZA", "Noel Rosa de Souza",
                 "NOEL ROSA DE SOUZA", "JOSE Maria Lima Santos", "Rui Barbosa Lima", "ISAAC NEWTON DA SILVA",
                 "Leo Silva Dias", "JOAO PEDRO SOUZA", "Joao Pedro Souza Lima", "Ruth Maria Lima"]
        for nome in nomes:
            with self.subTest(nome=nome):
                self.assertEqual(extrator._limpar_nome(nome), nome.upper())

    def test_nome_correto_com_o_rotulo_lido_direito_continua_igual(self):
        for rotulo in ("NOME", "NOME:", "NOM", "NOME COMPLETO"):
            with self.subTest(rotulo=rotulo):
                r = self.extrair(f"{rotulo} Marcos Antonio da Silva Santos")
                self.assertEqual(campo(r, "nome"), self.NOME)


class NomeEntreMarcasTest(unittest.TestCase):
    """O nome impresso entre << >> (verso de alguns RGs de Pernambuco) vale só pelo que está entre as marcas.

    Caso real: o OCR leu o << como letras ("NUM EDUARDO ...") e a moldura do documento como "EE" e "E"; essas sobras
    entravam no nome. Os nomes e números abaixo são fictícios."""

    NOME = "MARCOS ANTONIO DA SILVA SANTOS"

    def test_moldura_fora_das_marcas_nao_entra_no_nome(self):
        for linha in ["EE << MARCOS ANTONIO DA SILVA SANTOS >> E", "KK << MARCOS ANTONIO DA SILVA SANTOS >> CC",
                      "<<ção S E] << MARCOS ANTONIO DA SILVA SANTOS >> 5", "<< MARCOS ANTONIO DA SILVA SANTOS >> DA",
                      "i << MARCOS ANTONIO DA SILVA SANTOS +> E"]:
            with self.subTest(linha=linha):
                self.assertEqual(extrator._limpar_nome(linha), self.NOME)
                self.assertTrue(extrator._parece_nome(linha))

    def test_marca_de_abertura_lida_como_letras_nao_entra_no_nome(self):
        for abertura in ["num", "NUM", "nu", "KK", "um", "nun", "Cc", "K<"]:
            linha = f"{abertura} MARCOS ANTONIO DA SILVA SANTOS >>"
            with self.subTest(linha=linha):
                self.assertEqual(extrator._limpar_nome(linha), self.NOME)

    def test_marca_de_fechamento_lida_como_letras_nao_entra_no_nome(self):
        for fechamento in ["sam", "SAM", "CC", "xx", "5 E"]:
            linha = f"<< MARCOS ANTONIO DA SILVA SANTOS {fechamento}"
            with self.subTest(linha=linha):
                self.assertEqual(extrator._limpar_nome(linha), self.NOME)

    def test_minuscula_solta_na_ponta_de_nome_em_maiusculas_sai_mesmo_sem_marcas(self):
        self.assertEqual(extrator._limpar_nome("num MARCOS ANTONIO DA SILVA SANTOS"), self.NOME)
        self.assertEqual(extrator._limpar_nome("MARCOS ANTONIO DA SILVA SANTOS sam"), self.NOME)
        self.assertEqual(extrator._limpar_nome("MARIA da SILVA SANTOS"), "MARIA DA SILVA SANTOS")  # particula minuscula e nome

    def test_nome_curto_de_verdade_continua_quando_a_marca_se_perdeu(self):
        for nome in ["ANA MARIA DA SILVA", "EVA LIMA SANTOS", "IVO DE SOUZA LIMA", "LEO PAULO DA LUZ", "RUI BARBOSA LIMA"]:
            for linha in (f"{nome} >>", f"<< {nome}", f"<< {nome} >>"):
                with self.subTest(linha=linha):
                    self.assertEqual(extrator._limpar_nome(linha), nome)

    def test_rotulo_ao_lado_das_marcas_nao_e_tratado_como_moldura(self):
        """FILIACAO << PAI >> é a linha do pai: continua não sendo candidata a nome do hóspede."""
        for linha in ["FILIACAO << GERALDO ROCHA PEREIRA >>", "<< VITOR ISABELLE SANTOS MACHADO >> FILIACAO"]:
            with self.subTest(linha=linha):
                self.assertFalse(extrator._parece_nome(linha))

    def test_pai_na_linha_da_filiacao_nao_vira_o_hospede(self):
        linhas = ["REGISTRO GERAL DATA DE EXPEDICAO", "12.345.678 05/09/2019", "NOME", "<< MARCOS ANTONIO DA SILVA SANTOS >>",
                  "FILIACAO << GERALDO ROCHA PEREIRA >>", "<< MATHEUS EDUARDO COSTA FREITAS >>",
                  "NATURALIDADE DATA DE NASCIMENTO", "CARUARU - PE 17/08/2005"]
        self.assertEqual(campo(extrator.extrair(linhas, HOJE), "nome"), self.NOME)

    def test_marcas_trocadas_de_lugar_ou_sem_miolo_nao_apagam_a_linha(self):
        self.assertEqual(extrator._limpar_nome(">> MARCOS ANTONIO DA SILVA SANTOS <<"), self.NOME)
        self.assertEqual(extrator._limpar_nome("<< >>"), "")


class VersoComNomeEntreMarcasTest(unittest.TestCase):
    """Verso de RG em que tudo (número, nome, filiação, nascimento, CPF) está no verso. Dados fictícios. Cada variante
    imita um estrago que o OCR faz de verdade: marca lida como letras, CPF partido, rótulos juntos ou separados."""

    ESPERADO = {"nome": "MARCOS ANTONIO DA SILVA SANTOS", "cpf": "11144477735", "data_nascimento": "2005-08-17"}

    def verso(self, nome="<< MARCOS ANTONIO DA SILVA SANTOS >>", cpf="111.444.777-35", nascimento=("CARUARU - PE 17/08/2005",),
              rotulos=("NATURALIDADE DATA DE NASCIMENTO",), nome_rotulo=("NOME",)):
        return (["VALIDA EM TODO O TERRITORIO NACIONAL", "REGISTRO GERAL DATA DE EXPEDICAO", "12.345.678 05/09/2019"]
                + list(nome_rotulo) + [nome, "FILIACAO", "<< JOSE CARLOS SANTOS >>", "<< MARIA DAS DORES DA SILVA >>"]
                + list(rotulos) + list(nascimento)
                + ["DOC.ORIGEM << CN. 38.935 L.A34 F.160V CART.", "CARUARU-PE 29.08.2005 >>", "CPF", cpf,
                   "ASSINATURA DO DIRETOR", "LEI N 7.116 DE 29/08/83"])

    def conferir(self, linhas):
        r = extrator.extrair(linhas, HOJE)
        for campo_, esperado in self.ESPERADO.items():
            self.assertEqual(campo(r, campo_), esperado, campo_)
        return r

    def test_verso_limpo(self):
        self.conferir(self.verso())

    def test_marca_de_abertura_lida_como_letras(self):
        for abertura in ("num", "NUM", "KK", "nu"):
            with self.subTest(abertura=abertura):
                self.conferir(self.verso(nome=f"{abertura} MARCOS ANTONIO DA SILVA SANTOS >>"))

    def test_moldura_lida_como_letras_dos_dois_lados(self):
        self.conferir(self.verso(nome="EE << MARCOS ANTONIO DA SILVA SANTOS >> E"))

    def test_rotulo_nome_lido_como_lixo(self):
        for rotulo in ("NUM", "MOMG", "N0ME", "UNV"):
            with self.subTest(rotulo=rotulo):
                self.conferir(self.verso(nome_rotulo=(rotulo,)))

    def test_cpf_partido_no_meio_de_um_grupo_e_com_o_rotulo_lido_errado(self):
        for cpf, rotulo in [("111.444.7 77-35", "CPF"), ("111.444.777-35", "CPE"), ("111.444.7 77-35", "OPF"),
                            ("111 444 777 35", "CPF"), ("111.444.777.35", "GPF")]:
            with self.subTest(cpf=cpf, rotulo=rotulo):
                linhas = self.verso(cpf=cpf)
                linhas[linhas.index("CPF")] = rotulo
                self.conferir(linhas)

    def test_cpf_sem_o_rotulo_lido(self):
        linhas = [l for l in self.verso(cpf="111.444.777-35") if l != "CPF"]
        self.conferir(linhas)

    def test_nascimento_com_rotulo_e_valor_na_mesma_linha_ou_separados(self):
        for rotulos, nascimento in [(("NATURALIDADE", "DATA DE NASCIMENTO"), ("CARUARU - PE", "17/08/2005")),
                                    (("NATURALIDADE DATA DE NASCIMENTO",), ("17/08/2005", "CARUARU - PE")),
                                    (("DATA DE NASCIMENTO",), ("CARUARU - PE 17/08/2005",)),
                                    (("NATURALIDADE DATA DE NASCIMENTO",), ("CARUARU - PE 17/08/2OO5",)),
                                    (("NATURALIDADE DATA DE NASC1MENTO",), ("CARUARU - PE 17/08/2005",)),
                                    (("NATURALIDADE DATA DE NASCIMENTO",), ("CARUARU - PE 17 08 2005",)),
                                    (("NATURALIDADE DATA DE NASCIMENTO",), ("CARUARU - PE 17-08-2005",))]:
            with self.subTest(rotulos=rotulos, nascimento=nascimento):
                self.conferir(self.verso(rotulos=rotulos, nascimento=nascimento))


class TipoDoDocumentoEVirouNumeroTest(unittest.TestCase):
    """Dois erros vistos com o EasyOCR em RGs de Pernambuco (dados fictícios): a palavra CNH no verso do RG fazia dele uma
    CNH, e o número do RG ao lado de um pedaço de outro número virava "registro de CNH"."""

    VERSO_DO_RG = ["REGISTRO GERAL 12.345.678 DATA DE EXPEDICAO 16/04/2020", "NOME", "MARCOS ANTONIO DA SILVA SANTOS",
                   "DATA DE NASCIMENTO", "17/08/1990", "CPF 111.444.777-35",
                   "TITULO ELEITOR CIPS SERIE UF Polegar Direito", "PIS/PASEP IDENTIDADE PROFISSIONAL", "CNH CERT. MILITAR"]

    def test_a_palavra_cnh_no_verso_do_rg_nao_o_transforma_em_cnh(self):
        r = extrator.extrair(self.VERSO_DO_RG, HOJE)
        self.assertEqual(r["tipo_documento"], "RG")
        self.assertEqual(campo(r, "numero_documento"), "12.345.678")
        self.assertEqual(r["campos"]["numero_documento"]["tipo_numero"], "RG")

    def test_titulo_do_rg_estragado_pelo_ocr_tambem_vale_como_sinal_de_rg(self):
        for titulo in ("RUGISIRO GRal 12.345.678", "REGISTRO GERAL 12.345.678", "RUGISTRO GERAI 12.345.678"):
            with self.subTest(titulo=titulo):
                linhas = ["CARTEISA DE IDENTIDADE", titulo, "Cnh", "CPF 111.444.777-35"]
                self.assertEqual(extrator.extrair(linhas, HOJE)["tipo_documento"], "RG")
        linhas = ["CARTELGA DE IDENTIDADE", "Cnh"]
        self.assertEqual(extrator.extrair(linhas, HOJE)["tipo_documento"], "RG")

    def test_cnh_sem_a_palavra_habilitacao_mas_com_a_sigla_continua_cnh(self):
        linhas = ["CNH", "NOME E SOBRENOME", "JOAO PEDRO ALMEIDA LIMA", "CPF 111.444.777-35", "No REGISTRO 98765432100"]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(r["tipo_documento"], "CNH")
        self.assertEqual(campo(r, "numero_documento"), "98765432100")

    def test_habilitacao_continua_decidindo_mesmo_com_cara_de_rg(self):
        linhas = ["CARTEIRA NACIONAL DE HABILITACAO", "DOC. IDENTIDADE / ORG. EMISSOR / UF", "12.345.678-9 SSP SP", "CNH"]
        self.assertEqual(extrator.extrair(linhas, HOJE)["tipo_documento"], "CNH")

    def test_rg_com_pontos_ao_lado_de_pedaco_de_outro_numero_nao_vira_registro_de_cnh(self):
        # Sem nenhum sinal do tipo (tudo ilegível), o G54 que o OCR leu na frente do número completava 11 dígitos.
        linhas = ["G54 22.334.455 14/11/2018", "<< MARCOS ANTONIO DA SILVA SANTOS >>", "CPF 111.444.777-35"]
        r = extrator.extrair(linhas, HOJE)
        self.assertEqual(r["tipo_documento"], "DESCONHECIDO")
        self.assertEqual(campo(r, "numero_documento"), "22.334.455")
        self.assertEqual(r["campos"]["numero_documento"]["tipo_numero"], "RG")

    def test_registro_de_cnh_sem_rotulo_e_sem_pontos_continua_sendo_achado(self):
        linhas = ["JOAO PEDRO ALMEIDA LIMA", "111.444.777-35 98765432101"]
        self.assertEqual(campo(extrator.extrair(linhas, HOJE), "numero_documento"), "98765432101")


class LeiturasDoTabletTest(unittest.TestCase):
    """Estragos vistos em leituras de verdade no tablet (RG de Pernambuco, verso com tudo). Dados fictícios: o ruído é o
    mesmo, o nome, o CPF, o RG e as datas são inventados."""

    ESPERADO = {"nome": "MARCOS ANTONIO PEREIRA", "cpf": "52998224725", "data_nascimento": "2003-06-21",
                "numero_documento": "12.345.678"}

    def leitura(self, abertura_do_nome, cpf):
        return [
            "REPUBUCAFEDERATIVADOBRASIL", "CStaD) dl Pekna miuco Seckliakia De Dllesa S0 1ai O8R-47",
            "Astitl to de ide ntipicaca  Tavakps AlRii", "1", "Mareos_Antoniv 7s9inaturaoo ntuUAn Perera",
            "CarTEIRA DeIDENTIDADE", "O", "VALDA EM ToDO O TERRITORIO NACIONAL", "RegistRo Geral DaTA De",
            "12.345.678 Expedicao 12/03/2018", "nome", abertura_do_nome + " MARCOS ANTONIO PEREIRA >>", "FiliACAO",
            "V << LUCIA DE ALMEIDA SOUZA >> << JOSE LIMA PEREIRA >>", "12 natuRaLIDADE Oaiadenascieno",
            "SURUBIM Fe 21/06/2003", "J Doc OrigeM << CM,38.935LA34 F,160V CART.",
            ") CPf SURUBIM-FE 29.08 z90s7/ > Qvo Vho", cpf + " Faoko  'nyisinuk Goe Ca (ralho",
            "ASSINATURADO]  3r98k\"T Pulilia Civil", "LeiNe 7.116 DE 29/00/83} 0", "419/2491/1011505 {Sa780) F 8 15-15 0no",
        ]

    def conferir(self, linhas):
        r = extrator.extrair(linhas, HOJE)
        for campo_, esperado in self.ESPERADO.items():
            self.assertEqual(campo(r, campo_), esperado, campo_)
        return r

    def test_cpf_com_um_digito_lido_como_mais_e_a_virgula_dobrada(self):
        """529.982.247-25 lido como `529.982,.24+-25` (o 7 virou +): só um valor fecha os dígitos verificadores."""
        r = self.conferir(self.leitura("<<", "529.982,.24+-25"))
        self.assertEqual(r["campos"]["cpf"]["origem"], "inferido")  # palpite: o hóspede confere

    def test_marca_de_abertura_lida_como_menor_e_letra(self):
        for abertura in ("<e", "<E", "<c", "<<e", "<k"):
            with self.subTest(abertura=abertura):
                self.conferir(self.leitura(abertura, "529.982.247-25"))

    def test_letra_solta_antes_da_marca_de_fechamento(self):
        linhas = self.leitura("<<", "529.982.247-25")
        linhas[linhas.index("<< MARCOS ANTONIO PEREIRA >>")] = "<< MARCOS ANTONIO PEREIRA e>"
        self.conferir(linhas)

    def test_nome_certo_continua_igual_com_a_marca_boa(self):
        self.conferir(self.leitura("<<", "529.982.247-25"))

    def test_nomes_de_verdade_nao_perdem_letra_nenhuma(self):
        for nome in ("<< MARIA E SILVA SANTOS >>", "<< MARCOS A SILVA SANTOS >>", "<< ANA MARIA SOUZA >>",
                     "<<EDIVANI DE MOURA BATISTA >>"):
            with self.subTest(nome=nome):
                esperado = nome.replace("<<", "").replace(">>", "").strip()
                linhas = ["NOME", nome, "FILIACAO", "<< JOSE CARLOS SANTOS >>", "<< MARIA DAS DORES DA SILVA >>"]
                self.assertEqual(campo(extrator.extrair(linhas, HOJE), "nome"), esperado)

    def test_simbolo_no_cpf_nunca_vira_digito_inventado(self):
        """Um símbolo no lugar de dígito só é aceito se UM valor fechar os dígitos verificadores; senão não há CPF."""
        for cpf in ("529.982,.24+-26", "529.9+2,.24+-25", "5+9.9*2.24+-25", "+++.982.247-25"):
            with self.subTest(cpf=cpf):
                valor = campo(extrator.extrair(["CPF", cpf], HOJE), "cpf")
                self.assertTrue(valor is None or extrator.cpf_valido(valor), valor)
                self.assertTrue(valor is None or valor.isdigit(), valor)

    def test_telefone_e_outros_numeros_com_mais_nao_viram_cpf(self):
        for linha in ("+55 81 99999-9999", "TEL +55 (81) 3333-4444 RAMAL 12"):
            with self.subTest(linha=linha):
                self.assertIsNone(campo(extrator.extrair([linha], HOJE), "cpf"))

    def test_coringa_so_vale_para_o_cpf(self):
        """O registro da CNH e o RG seguem lidos como antes: um + no meio quebra a sequência."""
        self.assertEqual(extrator._corridas_de_digitos("12345+78901"), [])  # a palavra toda fica de fora
        self.assertEqual([len(c) for c in extrator._corridas_de_digitos("12345+78901", com_coringas=True)], [11])


class CodigoDoExtratorTest(unittest.TestCase):
    def test_nenhuma_funcao_ou_constante_definida_duas_vezes(self):
        """Uma definição repetida deixa a de baixo valendo em silêncio (já aconteceu: uma cópia velha da escolha do nome)."""
        import ast
        from pathlib import Path
        arvore = ast.parse(Path(extrator.__file__).read_text(encoding="utf-8"))
        nomes = []
        for n in arvore.body:
            if isinstance(n, ast.FunctionDef):
                nomes.append(n.name)
            elif isinstance(n, ast.Assign):
                nomes += [t.id for t in n.targets if isinstance(t, ast.Name)]
        repetidos = sorted({n for n in nomes if nomes.count(n) > 1})
        self.assertEqual(repetidos, [])


if __name__ == "__main__":
    unittest.main()
