"""Extrai os campos de CNH, RG e CIN a partir das linhas de texto do OCR.

Os documentos mudam conforme o estado, o ano de emissão e o tipo (CNH antiga,
CNH nova, RG de cada estado, Carteira de Identidade Nacional). Por isso o
extrator não depende da posição dos campos: procura rótulos conhecidos, aceita
o valor na mesma linha ou na linha de baixo e, quando não acha o rótulo, usa
regras de apoio e marca o campo como "inferido" para o recepcionista revisar.
"""
import itertools
import re
import unicodedata
from datetime import date
from difflib import SequenceMatcher
from functools import lru_cache

CAMPOS = ("nome", "cpf", "data_nascimento", "numero_documento")

# Palavras de cabeçalho e de rótulo que nunca fazem parte de um nome: uma linha com qualquer uma delas não é nome.
_CABECALHO_FORTE = {
    "REPUBLICA", "FEDERATIVA", "MINISTERIO", "SECRETARIA", "CARTEIRA", "HABILITACAO", "IDENTIDADE",
    "DEPARTAMENTO", "TRANSITO", "FILIACAO", "ASSINATURA", "VALIDADE", "CATEGORIA", "DOCUMENTO", "ESTADO",
    "REGISTRO", "EMISSAO", "ORGAO", "EMISSOR", "FICTICIO", "TESTE", "NOME", "SOBRENOME", "NAME",
    "NATURALIDADE", "OBSERVACOES", "DETRAN", "INSTITUTO", "SEGURANCA", "PUBLICA", "CPF", "DATA", "LOCAL",
    "SOMENTE", "PARA", "MODELO", "POLICIA", "TITULAR", "TERRITORIO", "IDENTIFICACAO", "EXPEDICAO",
    "IMPRESSAO", "DIGITAL", "POLEGAR", "GOVERNO", "CIDADES", "PORTADOR", "DEFESA", "SOCIAL",
    # Cabeçalhos de outros estados e das CNHs mais novas (nenhuma dessas palavras é nome de pessoa).
    "PERICIA", "TECNICO", "CIENTIFICA", "DIRETORIA", "SUPERINTENDENCIA", "COORDENADORIA", "DELEGACIA",
    "INFRAESTRUTURA", "FORENSE", "GESTAO", "INOVACAO", "SERVICOS", "TRANSPORTES", "SURNAME", "LICENSE", "DRIVER", "PERMISO", "CONDUCCION", "TITULAR",
}
# Palavras de cabeçalho que também são sobrenomes (Maria do Nascimento, José Brasil): só denunciam um
# cabeçalho quando aparecem em dupla ("FEDERAL DO BRASIL", "LOCAL DE NASCIMENTO").
_CABECALHO_FRACO = {"BRASIL", "NASCIMENTO", "NACIONAL", "FEDERAL", "CIVIL", "GERAL"}
# Frases de cabeçalho, comparadas com a linha inteira: pegam a leitura muito estragada, em que nenhuma palavra
# sobrou para ser reconhecida sozinha (DEPUBUCA TEDERAIVADO BNASN). As curtas exigem semelhança maior, porque um
# nome de verdade se parece um pouco mais com uma frase curta do que com uma longa.
_FRASES_CABECALHO = (
    "REPUBLICA FEDERATIVA DO BRASIL", "SECRETARIA DE SEGURANCA PUBLICA", "SECRETARIA DE DEFESA SOCIAL",
    "CARTEIRA NACIONAL DE HABILITACAO", "CARTEIRA DE IDENTIDADE NACIONAL", "DEPARTAMENTO NACIONAL DE TRANSITO",
    "INSTITUTO DE IDENTIFICACAO", "INSTITUTO DE IDENTIFICACAO TAVARES BURIL", "INSTITUTO DE IDENTIFICACAO FELIX PACHECO", "INSTITUTO FELIX PACHECO",
    "DEPARTAMENTO DE IDENTIFICACAO", "DEPARTAMENTO DE POLICIA TECNICA", "DEPARTAMENTO GERAL DE POLICIA TECNICO CIENTIFICA",
    "SECRETARIA DE ESTADO DE SEGURANCA", "SECRETARIA DA SEGURANCA PUBLICA", "SECRETARIA DA SEGURANCA PUBLICA E DEFESA SOCIAL",
    "PERICIA FORENSE DO ESTADO", "DRIVER LICENSE PERMISO DE CONDUCCION",
    "INSTITUTO DE IDENTIFICACAO RICARDO GUMBLETON DAUNT", "INSTITUTO GERAL DE PERICIAS", "IMPRESSAO DIGITAL POLEGAR DIREITO", "MINISTERIO DA JUSTICA E SEGURANCA PUBLICA",
    "REGISTRO GERAL", "CARTEIRA DE IDENTIDADE", "POLICIA CIVIL DO ESTADO",
    "ASSINATURA DO PORTADOR", "GOVERNO DO ESTADO", "IMPRESSAO DIGITAL",
    "MINISTERIO DAS CIDADES", "DEPARTAMENTO ESTADUAL DE TRANSITO", "MINISTERIO DOS TRANSPORTES",
    "MINISTERIO DA GESTAO E DA INOVACAO EM SERVICOS PUBLICOS", "SECRETARIA NACIONAL DE TRANSITO",
)
# Os cabeçalhos dos RGs e das CNHs repetem o nome do estado (ESTADO DE PERNAMBUCO, POLÍCIA CIVIL DE PERNAMBUCO, GOVERNO DO
# ESTADO DE SÃO PAULO). Nome de estado sozinho não é palavra de cabeçalho (pode ser sobrenome), mas a frase inteira é.
_ESTADOS = (
    "ACRE", "ALAGOAS", "AMAPA", "AMAZONAS", "BAHIA", "CEARA", "DISTRITO FEDERAL", "ESPIRITO SANTO", "GOIAS", "MARANHAO",
    "MATO GROSSO", "MATO GROSSO DO SUL", "MINAS GERAIS", "PARA", "PARAIBA", "PARANA", "PERNAMBUCO", "PIAUI",
    "RIO DE JANEIRO", "RIO GRANDE DO NORTE", "RIO GRANDE DO SUL", "RONDONIA", "RORAIMA", "SANTA CATARINA", "SAO PAULO",
    "SERGIPE", "TOCANTINS",
)
_MODELOS_COM_ESTADO = (
    "ESTADO DE {}", "ESTADO DO {}", "POLICIA CIVIL DE {}", "POLICIA CIVIL DO {}", "POLICIA CIVIL DA {}",
    "POLICIA CIVIL DO ESTADO DE {}", "POLICIA CIVIL DO ESTADO DO {}", "GOVERNO DO ESTADO DE {}", "GOVERNO DO ESTADO DO {}",
    "GOVERNO DE {}", "SECRETARIA DE SEGURANCA PUBLICA DE {}", "SECRETARIA DE SEGURANCA PUBLICA DO {}",
    "SECRETARIA DE DEFESA SOCIAL DE {}", "INSTITUTO DE IDENTIFICACAO DE {}", "INSTITUTO DE IDENTIFICACAO DO {}",
    "SECRETARIA DA SEGURANCA PUBLICA DO ESTADO DE {}", "SECRETARIA DA SEGURANCA PUBLICA DO ESTADO DO {}",
)
# Estados com nome de uma palavra só e longo o bastante para não ser confundido com sobrenome (Bahia, Ceará, Acre e Paulo ficam
# de fora): "... DE PERNAMBUCO" no fim de uma linha é cabeçalho, mesmo com o resto da linha estragado pelo OCR.
_ESTADOS_LONGOS = ("ALAGOAS", "AMAZONAS", "MARANHAO", "PARAIBA", "PERNAMBUCO", "RONDONIA", "RORAIMA", "SERGIPE", "TOCANTINS")
_FRASES_COM_ESTADO = tuple(m.format(e) for m in _MODELOS_COM_ESTADO for e in _ESTADOS)
_SEMELHANCA_FRASE_COM_ESTADO = 0.72  # são muitas frases geradas, com palavras comuns: exigem mais semelhança que as escritas à mão
_SEMELHANCA_FRASE_LONGA = 0.66
_SEMELHANCA_FRASE_CURTA = 0.78
_SEMELHANCA_PALAVRA = 0.72   # palavra longa, quase do tamanho da de cabeçalho, bem parecida com ela


_PARTICULAS = {"DE", "DA", "DO", "DAS", "DOS", "E"}
_UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())


def _norm(texto):
    """Maiúsculas e sem acento, mantendo o mesmo tamanho da linha original."""
    return "".join(unicodedata.normalize("NFD", c)[0] for c in texto).upper()


# ---------------------------------------------------------------- tipo
def _tem_palavra(tokens, palavra, tolerancia):
    return any(abs(len(t) - len(palavra)) <= tolerancia and _distancia(t, palavra, tolerancia) <= tolerancia for t in tokens)


def _sinais_de_rg(texto, tokens):
    """O texto traz o título do RG (REGISTRO GERAL, CARTEIRA DE IDENTIDADE), mesmo com letras trocadas pelo OCR?"""
    if "REGISTRO GERAL" in texto or re.search(r"\bRG\b|CARTEIRA\s+DE\s+IDENTIDADE", texto):
        return True
    return any(_distancia(a, "REGISTRO", 2) <= 2 and _distancia(b, "GERAL", 2) <= 2 for a, b in zip(tokens, tokens[1:])) or any(
        _distancia(a, "CARTEIRA", 2) <= 2 and b == "DE" and _distancia(c, "IDENTIDADE", 2) <= 2
        for a, b, c in zip(tokens, tokens[1:], tokens[2:]))


def detectar_tipo(linhas):
    texto = " ".join(_norm(l) for l in linhas)
    tokens = re.findall(r"[A-Z0-9|!]+", texto)  # palavras como o OCR as leu, com letras trocadas
    if "HABILITACAO" in texto or _tem_palavra(tokens, "HABILITACAO", 2):
        return "CNH"
    # A sigla CNH sozinha é pista fraca: o verso do RG lista os documentos apresentados (título de eleitor, CPF, PIS, CNH...)
    # e o OCR às vezes lê essa palavra. Só vale quando nada no texto indica que é um RG.
    if re.search(r"\bCNH\b", texto) and not _sinais_de_rg(texto, tokens):
        return "CNH"
    if ("IDENTIDADE NACIONAL" in texto or re.search(r"\bCIN\b", texto)
            or _tem_palavra(tokens, "IDENTIDADENACIONAL", 3)
            or any(_distancia(a, "IDENTIDADE", 2) <= 2 and _distancia(b, "NACIONAL", 2) <= 2 for a, b in zip(tokens, tokens[1:]))):
        return "CIN"
    if ("REGISTRO GERAL" in texto or "IDENTIDADE" in texto or re.search(r"\bRG\b", texto)
            or _tem_palavra(tokens, "IDENTIDADE", 2)):
        return "RG"
    return "DESCONHECIDO"


# ----------------------------------------------------------------- CPF
_TROCA_DIGITO = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1"})
_CPF = re.compile(
    r"(?<![0-9])([0-9OoIl]{3})[.\s]?([0-9OoIl]{3})[.\s]?([0-9OoIl]{3})\s?[-.\s]?\s?([0-9OoIl]{2})(?![0-9])"
)


def cpf_valido(digitos):
    if len(digitos) != 11 or not digitos.isdigit() or digitos == digitos[0] * 11:
        return False
    for tamanho in (9, 10):
        soma = sum(int(digitos[i]) * (tamanho + 1 - i) for i in range(tamanho))
        if (soma * 10) % 11 % 10 != int(digitos[tamanho]):
            return False
    return True


# Letras que o OCR lê no lugar de um dígito, e os outros dígitos que a mesma letra pode ser (só usados quando o dígito
# de verificação do CPF não fecha com a primeira leitura).
_PARECE_DIGITO = {**dict.fromkeys("OoQD", "0"), **dict.fromkeys("Ili|!", "1"), **dict.fromkeys("Zz", "2"),
                  **dict.fromkeys("Ss", "5"), "B": "8", **dict.fromkeys("Gb", "6"), "T": "7"}
_OUTRO_DIGITO = {"0": "86", "1": "7", "2": "7", "5": "86", "8": "36", "6": "0", "7": "1"}
_SEPARADORES = set(".,:;-–—_~ ")
# Símbolo que o OCR põe no lugar de UM dígito que não conseguiu ler (o 4 de 714 saiu como "+"): vale como dígito
# desconhecido, que só é aceito se os dígitos verificadores do CPF fecharem com um único valor.
_CORINGAS = set("+*#?")
_ROTULO_CPF = re.compile(r"(?<![A-Z])[CG][PR][FE](?![A-Z])")  # CPF, e o que o OCR faz com ele: CPE, GPF, CRF
_MAX_LETRAS_TROCADAS = 3


def _corridas_de_digitos(texto, com_coringas=False):
    """Sequências de dígitos (ou letras parecidas com dígito) como o OCR deixa um CPF ou um registro, com pontuação
    e espaços no meio: [[(digito, era_letra, caractere_lido), ...], ...].

    Cada palavra (pedaço sem espaço) só entra se for toda feita de dígitos, letras parecidas com dígito e pontuação,
    e tiver ao menos um dígito de verdade: DATA, SSP e 27/07/2025 interrompem a sequência em vez de entrar nela.
    Com `com_coringas`, um símbolo (+, *) vale como um dígito que o OCR não leu: vira "?" (só o CPF usa isso)."""
    corridas, atual = [], []
    for palavra in texto.split():
        numerica = (any(c.isascii() and c.isdigit() for c in palavra)
                    and all((c.isascii() and c.isdigit()) or c in _PARECE_DIGITO or c in _SEPARADORES
                            or (com_coringas and c in _CORINGAS) for c in palavra))
        if not numerica or len(atual) >= 11:  # já são 11: o que vem depois é outro campo (a data de nascimento...)
            if atual:
                corridas.append(atual)
                atual = []
        if numerica:
            atual.extend((c, False, c) if c.isascii() and c.isdigit()
                         else ("?", True, c) if c in _CORINGAS else (_PARECE_DIGITO[c], True, c)
                         for c in palavra if (c.isascii() and c.isdigit()) or c in _PARECE_DIGITO
                         or (com_coringas and c in _CORINGAS))
    if atual:
        corridas.append(atual)
    return corridas


def _melhor_leitura(janela):
    """As 11 posições de `janela` viram um CPF. Se a leitura direta não fecha nos dígitos verificadores, tenta as
    outras leituras das letras trocadas; só aceita a correção quando ela é a única que fecha."""
    base = [d for d, _, _ in janela]
    direto = "".join(base)
    if cpf_valido(direto):
        return direto, True, False
    sem_leitura = base.count("?")  # dígito que o OCR não leu (símbolo no lugar): sem a correção não há CPF a devolver
    if sem_leitura > 1:
        return None, False, False
    letras = [i for i, (_, era_letra, _) in enumerate(janela) if era_letra]
    if not letras or len(letras) > _MAX_LETRAS_TROCADAS:
        return (None if sem_leitura else direto), False, False
    validos = set()
    opcoes = [("0123456789" if base[i] == "?" else (base[i], *_OUTRO_DIGITO.get(base[i], ""))) for i in letras]
    for combinacao in itertools.product(*opcoes):
        tentativa = list(base)
        for i, d in zip(letras, combinacao):
            tentativa[i] = d
        texto = "".join(tentativa)
        if cpf_valido(texto):
            validos.add(texto)
    if len(validos) == 1:
        return validos.pop(), True, True
    return (None if sem_leitura else direto), False, False


# Dígitos que o OCR troca entre si (8 lido como 6, 1 como 7...). Só entram na correção do CPF, que é conferida pelos
# dígitos verificadores; e o resultado ainda aparece como "Confira" para o hóspede.
_DIGITOS_CONFUNDIDOS = {"0": "68", "1": "7", "2": "7", "3": "8", "5": "68", "6": "058", "7": "12", "8": "0356", "9": "4"}


def _corrigir_um_digito(digitos):
    """CPF que não fecha nos dígitos verificadores, com UM dígito trocado por outro parecido: devolve a correção se
    for a única que fecha (se mais de uma fecha, não dá para saber qual é a certa)."""
    achados = set()
    for i, d in enumerate(digitos):
        for outro in _DIGITOS_CONFUNDIDOS.get(d, ""):
            tentativa = digitos[:i] + outro + digitos[i + 1:]
            if cpf_valido(tentativa):
                achados.add(tentativa)
    return achados.pop() if len(achados) == 1 else None


def _cpfs_da_corrida(corrida, rotulado):
    """CPFs possíveis numa sequência de dígitos: [(digitos, valido, corrigido)].

    Com rótulo, uma sequência de exatamente 11 vale mesmo que não feche; maior que 11, só a janela que fecha.
    Sem rótulo, só vale a sequência de exatamente 11 que fecha e tem quase todos os dígitos escritos como dígito."""
    for inicio in range(len(corrida) - 10):
        janela = corrida[inicio:inicio + 11]
        escritos = sum(not era_letra for _, era_letra, _ in janela)
        if escritos < 7:
            continue
        digitos, valido, corrigido = _melhor_leitura(janela)
        if digitos is None:
            continue
        exata = len(corrida) == 11
        if (valido and (rotulado or (exata and escritos >= 9))) or (rotulado and exata):
            if not valido and rotulado and exata and (certo := _corrigir_um_digito(digitos)):
                return [(certo, True, True)]
            return [(digitos, valido, corrigido)]  # a janela mais à esquerda: as seguintes só fecham por coincidência
    return []


def _achar_cpf(linhas):
    candidatos = []
    for i, linha in enumerate(linhas):
        n = _norm(linha)
        rotulo = _ROTULO_CPF.search(n)
        tem_rotulo_cpf = re.search(r"\bCPF\b", n) is not None or rotulo is not None
        tem_registro = "REGISTRO" in n and not tem_rotulo_cpf
        # O rótulo CPF pode estar na linha de cima do valor.
        rotulo_acima = i > 0 and _ROTULO_CPF.search(_norm(linhas[i - 1])) is not None
        so_valido = False
        if i > 0 and not rotulo and not rotulo_acima and "REGISTRO" in _norm(linhas[i - 1]):
            # Embaixo de "N REGISTRO VALIDADE" está o número do registro da CNH, que não é o CPF. Mas na CNH nova o
            # CPF e o registro ficam lado a lado ("CPF  Nº REGISTRO", e o OCR às vezes lê o CPF como PI): com dois
            # números na linha, o CPF é o que fecha nos dígitos verificadores.
            if sum(len(c) >= 9 for c in _corridas_de_digitos(linha)) < 2:
                continue
            so_valido = True
        for ordem, m in enumerate(_CPF.finditer(linha)):
            digitos = "".join(m.groups()).translate(_TROCA_DIGITO)
            if not digitos.isdigit():
                continue
            if tem_registro:  # número de registro da CNH também tem 11 dígitos
                continue
            rotulado = tem_rotulo_cpf or rotulo_acima
            if so_valido and not cpf_valido(digitos):
                continue
            candidatos.append((cpf_valido(digitos), rotulado, 2, -i, -ordem, digitos, False))
        if tem_registro:
            continue
        # Leitura tolerante (letras no lugar de dígitos, vírgula no lugar de hífen, ponto perdido): depois do rótulo
        # na mesma linha, na linha de baixo do rótulo, ou numa linha sozinha que feche nos dígitos verificadores.
        trecho = linha[rotulo.end():] if rotulo else linha
        rotulado = rotulo is not None or rotulo_acima
        for ordem, corrida in enumerate(_corridas_de_digitos(trecho, com_coringas=True)):
            for digitos, valido, corrigido in _cpfs_da_corrida(corrida, rotulado):
                if so_valido and not valido:
                    continue
                candidatos.append((valido, rotulado, 0 if corrigido else 1, -i, -ordem, digitos, corrigido))
    if not candidatos:
        return None
    valido, rotulado, _, _, _, digitos, corrigido = max(candidatos)  # empate: o mais à esquerda (CPF vem antes do registro)
    # Um CPF que só fechou depois de trocar uma letra por outro dígito é um palpite: o hóspede confere.
    return {"valor": digitos, "origem": "rotulo" if rotulado and not corrigido else "inferido", "valido": valido}


# ---------------------------------------------------------------- datas
_DATA = re.compile(r"(?<!\d)(\d{2})\s?[/\-.]\s?(\d{2})\s?[/\-.]\s?(\d{4})(?!\d)")
# Data lida pelo OCR com letra no lugar de dígito (I9/O2/1984), pontuação trocada ou espaço no lugar da barra.
_D = "[0-9OoQDIli|!ZzSsBGbT]"
_DATA_TOLERANTE = re.compile(
    rf"(?<![0-9])({_D}{{2}}) ?(?:[/\-.,:] ?| )({_D}{{2}}) ?(?:[/\-.,:] ?| )({_D}{{4}})(?![0-9])"
)
SEM_SEPARADOR = 2  # "palpite" de valor 2: a data veio sem barras; só vale com o rótulo de nascimento ao lado ou em cima
_DATA_SEM_SEPARADOR = re.compile(r"(?<!\d)(0[1-9]|[12]\d|3[01])(0[1-9]|1[0-2])((?:19|20)\d{2})(?!\d)")
_LETRA_SEGURA = set("OoIli|!")  # O é sempre 0 e I/l é sempre 1 numa data; as outras (S, B, G, Z, T, D, Q) são palpite


def _numero_de(texto):
    """(valor, palpite): texto lido como número, e se alguma letra ambígua foi trocada por dígito."""
    saida, palpite = [], False
    for c in texto:
        if c.isdigit():
            saida.append(c)
        else:
            saida.append(_PARECE_DIGITO[c])
            palpite = palpite or c not in _LETRA_SEGURA
    return int("".join(saida)), palpite


def _ocorrencias_de_datas(linha):
    """Datas escritas na linha, valendo ou não: [(posicao, dia, mes, ano, palpite)]."""
    achadas = []
    for m in _DATA_TOLERANTE.finditer(linha):
        (dia, p1), (mes, p2), (ano, p3) = (_numero_de(g) for g in m.groups())
        achadas.append((m.start(), dia, mes, ano, p1 or p2 or p3))
    if not achadas and re.fullmatch(r"\W*\d{8}\W*", linha):
        # O OCR perdeu as barras (27101979). Só vale sozinha na linha, e sempre como palpite.
        m = _DATA_SEM_SEPARADOR.search(linha)
        if m:
            achadas.append((m.start(), int(m.group(1)), int(m.group(2)), int(m.group(3)), SEM_SEPARADOR))
    return achadas


def _datas_da_linha(linha, hoje=None):
    hoje = hoje or date.today()
    achadas = []
    for dia, mes, ano in _DATA.findall(linha):
        try:
            d = date(int(ano), int(mes), int(dia))
        except ValueError:
            continue
        if 1900 <= d.year <= hoje.year and d <= hoje:
            achadas.append(d)
    return achadas


# Rótulos de data: o que diz de quem é a data que vem junto (nascimento, ou expedição/validade/cartório, que não servem).
_ROT_NASC = re.compile(r"NAS[CK]|MAS[CK] ?[A-Z]{0,2}NTO|IMENTO|SCIMEN")
_ROT_OUTRA_DATA = re.compile(
    r"EXPEDIC|EMISSAO|VALIDADE|\b1\w?\W{0,3}HAB|PRIMEIRA\s+HAB"      # expedição, emissão, validade, 1ª habilitação
    r"|\bCN\b|\bCART\b|CARTORIO|CERTID|\bLIVRO\b|\bFLS?\b"           # certidão de origem (data do registro, não do nascimento)
)
_NUMERO_DE_RG = re.compile(r"(?<![\d.])\d{1,2}\.\d{3}\.\d{3}(?![\d.])")
_IDADE_MINIMA_SEM_ROTULO = 16


def _idade(nascimento, hoje):
    return hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))


def _rotulos_de_data(n):
    """Rótulos de data da linha (já normalizada), em ordem: [(inicio, fim, "nasc" | "outra")]."""
    achados = sorted((m.start(), m.end(), tipo)
                     for tipo, rx in (("nasc", _ROT_NASC), ("outra", _ROT_OUTRA_DATA)) for m in rx.finditer(n))
    juntos = []
    for ini, fim, tipo in achados:  # NASC + IMENTO, lidos separados, são um rótulo só
        if juntos and juntos[-1][2] == tipo and ini - juntos[-1][1] <= 2:
            juntos[-1] = (juntos[-1][0], fim, tipo)
        else:
            juntos.append((ini, fim, tipo))
    return juntos


def _dono_pela_linha_de_cima(info, i, k, total):
    """A data nº `k` (de `total`) da linha `i` não tem rótulo antes dela na mesma linha: de quem ela é, pelo rótulo
    impresso na linha de cima (RG e CNH trazem os rótulos numa linha e os valores na outra)? None = não dá para saber."""
    for j in (i - 1, i - 2):
        if j < 0:
            break
        _, rotulos, _, posicoes = info[j]
        if not rotulos:
            continue
        if any(pos > rotulos[0][0] for pos in posicoes):
            return None  # essa linha já tem os seus próprios valores: os rótulos dela não são desta data
        tipos = {r[2] for r in rotulos}
        if len(tipos) == 1:
            return tipos.pop()
        if len(rotulos) == total:  # vários rótulos e o mesmo número de datas: a ordem casa um com o outro
            return rotulos[k][2]
        return None
    return None


def _datas_com_dono(linhas, hoje):
    """Todas as datas válidas do texto: [(data, dono, indice_da_linha, palpite)], com dono "nasc", "outra" ou None."""
    info = []
    for linha in linhas:
        ocorrencias = _ocorrencias_de_datas(linha)
        datas = []
        for pos, dia, mes, ano, palpite in ocorrencias:
            try:
                d = date(ano, mes, dia)
            except ValueError:
                continue
            if 1900 <= d.year <= hoje.year and d <= hoje:
                datas.append((pos, d, palpite))
        # posicoes: toda data escrita na linha, valendo ou não
        info.append((_norm(linha), _rotulos_de_data(_norm(linha)), datas, [o[0] for o in ocorrencias]))
    saida = []
    for i, (_, rotulos, datas, _) in enumerate(info):
        for k, (pos, d, palpite) in enumerate(datas):
            antes = [r for r in rotulos if r[0] < pos]
            dono = antes[-1][2] if antes else _dono_pela_linha_de_cima(info, i, k, len(datas))
            if palpite == SEM_SEPARADOR and dono != "nasc":
                continue  # 27101979 sozinho pode ser o número do RG
            saida.append((d, dono, i, palpite))
    return saida


def _linha_de_registro(linha):
    """Linha do número do RG: a data que divide a linha com ele é a de expedição."""
    return _NUMERO_DE_RG.search(linha) is not None or "REGISTRO" in _norm(linha)


def _achar_nascimento(linhas, hoje=None):
    """Data de nascimento. Só vale a data cujo rótulo é NASCIMENTO; sem rótulo, vale a mais antiga entre as que
    não são de expedição, validade, certidão ou da linha do número do RG, e só se a pessoa tiver idade para
    isso (a data de expedição de um RG recente deixaria o hóspede com poucos anos). Uma data em que o OCR leu
    letra ambígua (S, B, G...) no lugar de dígito vira "inferido": o hóspede confere."""
    hoje = hoje or date.today()
    datas = _datas_com_dono(linhas, hoje)
    do_rotulo = [(d, palpite) for d, dono, _, palpite in datas if dono == "nasc"]
    if do_rotulo:
        escolhida, palpite = min(do_rotulo)
        return {"valor": escolhida.isoformat(), "origem": "inferido" if palpite else "rotulo"}
    sem_rotulo = [(d, palpite) for d, dono, i, palpite in datas
                  if dono is None and not _linha_de_registro(linhas[i]) and _idade(d, hoje) >= _IDADE_MINIMA_SEM_ROTULO]
    if sem_rotulo:
        # Emissão, validade e primeira habilitação são sempre mais novas que o nascimento.
        return {"valor": min(sem_rotulo)[0].isoformat(), "origem": "inferido"}
    return None


# ----------------------------------------------------------------- nome
# O OCR costuma errar a última letra do rótulo (NOMI, NOMF, N0ME): aceita essas variações.
_ROTULO_NOME = re.compile(r"^\s*N[O0]M[EI1LFC](?![A-Z0-9])(\s+[EÉ]\s*SOBRE\s*NOME|\s+COMPLETO)?(\s*[/:\-]\s*NAME)?\s*[:\-]?")
_ROTULO_NOME_COLADO = re.compile(r"^\s*N[O0]M[EI1LF]\b[:\-]?\s+(?=\S+\s+\S)", re.IGNORECASE)
_NOME_DE_OUTRA_PESSOA = re.compile(r"\s*(?:D[OAE]S?\s+)?(?:SOCIAL|PAI|MAE|PAIS|RESPONSAVEL)\b")
_OUTRO_NOME = re.compile(r"SOCIAL|\bPAI\b|\bMAE\b|\bPAIS\b|FILIACAO")


def _distancia(a, b, maximo):
    """Distância de edição entre duas palavras (para de contar quando passa de `maximo`)."""
    if abs(len(a) - len(b)) > maximo:
        return maximo + 1
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        atual = [i]
        for j, cb in enumerate(b, 1):
            atual.append(min(anterior[j] + 1, atual[j - 1] + 1, anterior[j - 1] + (ca != cb)))
        if min(atual) > maximo:
            return maximo + 1
        anterior = atual
    return anterior[-1]


def _semelhanca(a, b):
    return SequenceMatcher(None, a, b).ratio()


def _so_letras(texto):
    return re.sub(r"[^A-Z]", "", _norm(texto))


# Só palavras longas entram na comparação aproximada: com as curtas (DATA, LOCAL) o risco de confundir com
# nomes de verdade (DANTAS, LOCATELLI) é maior que o ganho.
_FORTES_LONGAS = sorted(p for p in _CABECALHO_FORTE if len(p) >= 6)
_FORTES_MUITO_LONGAS = sorted(p for p in _CABECALHO_FORTE if len(p) >= 8)


def _tolerancia(palavra):
    return 1 if len(palavra) <= 8 else 2


def _forte_aproximada(p):
    """A palavra é uma palavra de cabeçalho, mesmo com 1 ou 2 letras trocadas pelo OCR?"""
    if p in _CABECALHO_FORTE:
        return True
    if len(p) < 6:
        return False
    return any(_distancia(p, h, _tolerancia(h)) <= _tolerancia(h) for h in _FORTES_LONGAS)


def _palavra_de_cabecalho(p):
    """Palavra de cabeçalho, com erro de leitura (REPUBUCA, FEDERAIIVA) ou colada à vizinha
    (REPUBLICAFEDERATIVA, FEDERATIVADO)."""
    if _forte_aproximada(p):
        return True
    for i in range(3, len(p) - 2):
        a, b = p[:i], p[i:]
        if (_forte_aproximada(a) or a in _PARTICULAS) and (_forte_aproximada(b) or b in _PARTICULAS) \
                and max(len(a), len(b)) >= 5:
            return True
    # Palavra de cabeçalho colada ao que vem depois (INSTITUTOFELIX, de INSTITUTO FELIX PACHECO): palavra comprida
    # que começa com uma palavra de cabeçalho de 6 letras ou mais. Nome de pessoa não começa assim.
    return len(p) >= 11 and any(_forte_aproximada(p[:i]) for i in range(6, len(p) - 4))


def _parecida_com_cabecalho(p):
    """Palavra bem estragada que ainda lembra uma palavra longa de cabeçalho (DEPUBUCA, TEDERAIVADO)."""
    return len(p) >= 8 and any(abs(len(p) - len(h)) <= 2 and _semelhanca(p, h) >= _SEMELHANCA_PALAVRA
                               for h in _FORTES_MUITO_LONGAS)


_FRASES_E_LIMITES = None  # (letras da frase, semelhança mínima), montado na primeira vez que precisa


@lru_cache(maxsize=4096)
def _parecida_com_frase(n):
    global _FRASES_E_LIMITES
    letras = _so_letras(n)
    if len(letras) < 12:
        return False
    if _FRASES_E_LIMITES is None:
        _FRASES_E_LIMITES = [(f, _SEMELHANCA_FRASE_LONGA if len(f) >= 20 else _SEMELHANCA_FRASE_CURTA)
                             for f in (_so_letras(x) for x in _FRASES_CABECALHO)]
        _FRASES_E_LIMITES += [(_so_letras(x), _SEMELHANCA_FRASE_COM_ESTADO) for x in _FRASES_COM_ESTADO]
    for f, limite in _FRASES_E_LIMITES:
        comparador = SequenceMatcher(None, letras, f)
        if comparador.real_quick_ratio() >= limite and comparador.quick_ratio() >= limite and comparador.ratio() >= limite:
            return True
    return False


def _palavras(n):
    """Palavras de uma linha já normalizada, sem a pontuação grudada (DATA,LOCAL -> DATA LOCAL)."""
    return [t for t in (t.strip("-'") for t in re.split(r"[^A-Z0-9'\-]+", n)) if t]


_COMO_LETRA = str.maketrans("401856", "AOIBSG")  # o que o OCR lê no lugar de uma letra, só para comparar com rótulos
# Letras que o OCR troca por outras parecidas quando lê a palavra DATA (D→O, T→I, A→4): DATA vira OAIA, D4TA, DAIA.
_COMO_DATA = str.maketrans({"O": "D", "0": "D", "Q": "D", "I": "T", "1": "T", "7": "T", "4": "A"})
_NAO_E_DATA = {"MATA", "NATA", "LATA"}            # sobrenomes (Mata) que se parecem com DATA


def _lembra_data(p):
    """DATA, mesmo lida como D4TA, OATA, OAIA, DAIA, DAT ou ATA."""
    t = p.translate(_COMO_DATA)
    return t not in _NAO_E_DATA and 3 <= len(t) <= 5 and _distancia(t, "DATA", 1) <= 1


def _lembra_local(p):
    """LOCAL, mesmo lido como LOGAL, L0CAL ou LOCAI."""
    return 4 <= len(p) <= 6 and _distancia(p.translate(_COMO_LETRA), "LOCAL", 1) <= 1


def _eh_data(p):
    return p.startswith("DATA") or _lembra_data(p)


def _parece_nascimento(p):
    """NASCIMENTO, mesmo lido como MASCIMENTO, NASCINENTO, N4SCIMENTO ou SCIMENTO."""
    t = p.translate(_COMO_LETRA)
    return len(t) >= 7 and _distancia(t, "NASCIMENTO", 2) <= 2


_ROTULOS_DE_DATA = ("EMISSAO", "EXPEDICAO", "VALIDADE", "NASCIMENTO", "HABILITACAO")


def _rotulo_de_data_estragado(palavras):
    """DATA (ou o que sobrou dela: ATA, DAIA) seguida de EMISSAO / VALIDADE / EXPEDICAO mal lidos: ATA EMERSSAO."""
    for a, b in zip(palavras, palavras[1:]):
        if _eh_data(a) and len(b) >= 6 and any(_distancia(b.translate(_COMO_LETRA), r, 3) <= 3 for r in _ROTULOS_DE_DATA):
            return True
    return False


def _inicio_do_rotulo_de_data(palavras):
    """Posição onde começa um rótulo "DATA DE NASCIMENTO" (ou "DATA, LOCAL E UF DE NASCIMENTO") mal lido, ou None.

    NASCIMENTO sozinho pode ser sobrenome (JOAO NASCIMENTO, DAVI NASCIMENTO); só é rótulo quando vem depois de algo
    que lembra DATA, com no máximo palavrinhas (DE, E, UF, uma letra) ou LOCAL no meio."""
    for k, p in enumerate(palavras):
        if not _parece_nascimento(p):
            continue
        j = k
        while j > 0 and (len(palavras[j - 1]) <= 2 or _lembra_local(palavras[j - 1]) or _eh_data(palavras[j - 1])):
            j -= 1
        if any(_eh_data(w) for w in palavras[j:k]):
            return next(i for i in range(j, k) if _eh_data(palavras[i]))
    return None


def _parece_filiacao(p):
    """FILIACAO, mesmo lida como FILIAC4O, FIIIACAQ, FILACAO, FRACAO, FRIACAO ou TUIACAO (o OCR perde o "IL" do meio)."""
    p = p.translate(_COMO_LETRA)
    if 6 <= len(p) <= 9 and p.endswith("ACAO") and p[-5] in "IJULR":
        return True  # nenhum nome termina em -IACAO/-RACAO...; HABILITACAO (-TACAO) e EXPEDICAO (-ICAO) ficam de fora
    tolerancia = 2 if len(p) >= 7 else 1
    return len(p) >= 6 and _distancia(p, "FILIACAO", tolerancia) <= tolerancia


def _parece_filiacao_partida(a, b):
    """FILIACAO partida em duas palavras pelo OCR (FIL ACAO, FILI ACAO)."""
    junta = (a + b).translate(_COMO_LETRA)
    return len(junta) >= 7 and _distancia(junta, "FILIACAO", 2 if len(junta) >= 8 else 1) <= (2 if len(junta) >= 8 else 1)


def _termina_em_estado(palavras):
    """A linha termina em "DE/DO + estado" (POLICIA CIVIL DE PERNAMBUCO, GOVERNO DO ESTADO DE SERGIPE), mesmo estragada?"""
    if len(palavras) < 3:
        return False
    ultima, anterior = palavras[-1], palavras[-2]
    if len(ultima) < 6 or not (anterior in _PARTICULAS or len(anterior) <= 2):
        return False
    return any(abs(len(ultima) - len(e)) <= 2 and _semelhanca(ultima, e) >= 0.8 for e in _ESTADOS_LONGOS)


def _eh_cabecalho(n):
    """`n` (já normalizada, sem enfeites) é texto de cabeçalho ou rótulo, e não um nome?

    Quatro sinais, qualquer um basta: (1) uma palavra de cabeçalho, mesmo com letras trocadas; (2) só palavras
    "fracas" (FEDERAL DO BRASIL); (3) duas palavras longas que lembram palavras de cabeçalho; (4) a linha inteira
    parecida com uma frase de cabeçalho."""
    palavras = _palavras(n)
    if any(_palavra_de_cabecalho(p) or _parece_filiacao(p) for p in palavras):
        return True
    if _inicio_do_rotulo_de_data(palavras) is not None or _rotulo_de_data_estragado(palavras):
        return True
    # Palavra de cabeçalho partida no meio pelo OCR (HABIL TACAO, REPUB LICA, FIL ACAO).
    if any((len(a + b) >= 8 and _forte_aproximada(a + b)) or _parece_filiacao_partida(a, b)
           for a, b in zip(palavras, palavras[1:])):
        return True
    if _termina_em_estado(palavras):
        return True
    reais = [p for p in palavras if p not in _PARTICULAS]
    if len(reais) >= 2 and all(p in _CABECALHO_FRACO for p in reais):
        return True
    if sum(_parecida_com_cabecalho(p) for p in palavras) >= 2:
        return True
    return _parecida_com_frase(n)


# Enfeites que os documentos imprimem em volta do nome (<< NOME >>, « NOME ») e que o OCR lê como símbolos ou letras soltas.
_ENFEITE = re.compile(r"[<>«»|\[\]{}()*_~=^#@\\/]+")
_ENFEITE_DO_NOME = re.compile(r"<<|>>|«|»|^\W*<|>\W*$")


def _decorada(linha):
    return _ENFEITE_DO_NOME.search(linha) is not None


def _resto_de_enfeite(token):
    """Sobra de enfeite lida como letra solta (KK, CC) ou símbolo, nas pontas da linha."""
    if any(c.isdigit() for c in token):
        return False  # número (de uma data, de um documento) nunca é sobra de enfeite
    letras = re.sub(r"[^A-Za-zÀ-ÿ]", "", token)
    if _norm(letras) in _UFS or _norm(letras).rstrip(".") in ("JR", "SR"):
        return False  # sigla de estado (MG, SP, PR): cidade; JR e SR fazem parte do nome. Nenhum dos dois é enfeite
    return len(letras) < 3 and not any(v in _norm(letras) for v in "AEIOU")


# Nomes de até três letras que existem de verdade (e sobrenomes curtos): nunca são sobra de uma marca << >> mal lida.
_NOMES_CURTOS = {"ANA", "EVA", "IVO", "LEO", "LUA", "RUI", "ADA", "ARI", "ELI", "EMA", "IDA", "INA", "ISA", "IVA", "LEA",
                 "LIA", "LIZ", "MAX", "NEY", "NOE", "OTO", "RAI", "SOL", "TAI", "VIC", "ZE", "SA", "GIL", "LUZ", "VAZ",
                 "PAZ", "ROS", "LUI", "ABEL", "JOB", "BIA", "CAO", "SUN", "YAN", "LEE"}
_ABRE_ENFEITE = re.compile(r"[<«]+")
_FECHA_ENFEITE = re.compile(r"[>»]+")


def _sobra_de_marca(token, outros, fora_das_marcas=False):
    """Palavra que ficou no lugar de uma marca << ou >> que o OCR não leu como marca: até três letras (fora JR/SR e os
    nomes curtos de verdade, que podem fazer parte do nome) ou escrita em minúsculas (ou mista) num nome
    impresso em maiúsculas. Fora das marcas nada faz parte do nome: qualquer palavra de até três letras é sobra."""
    letras = _letras(token)
    if not letras:
        return True
    n = _norm(letras)
    if not fora_das_marcas and (n.rstrip(".") in ("JR", "SR") or n in _NOMES_CURTOS):
        return False  # (partícula nunca abre nem fecha um nome: DE, DA, E nas pontas também são sobra)
    if len(n) <= 3:
        return True
    grandes = [o for o in outros if len(_letras(o)) >= 3]
    return len(n) <= 5 and not letras.isupper() and bool(grandes) and all(_letras(o).isupper() for o in grandes)


def _marcas_do_enfeite(linha):
    """(abertura, fechamento): as marcas << e >> que cercam o nome, ou None para a que o OCR não leu. Com marcas
    repetidas, vale o primeiro par completo: a última abertura antes do primeiro fechamento que vem depois de alguma."""
    aberturas = list(_ABRE_ENFEITE.finditer(linha))
    fechamentos = list(_FECHA_ENFEITE.finditer(linha))
    if aberturas and fechamentos:
        depois = [f for f in fechamentos if f.start() >= aberturas[0].end()]
        if depois:
            fecha = depois[0]
            return [a for a in aberturas if a.end() <= fecha.start()][-1], fecha
        return aberturas[-1], None  # só há fechamento antes da abertura: é de outra coisa
    if aberturas:
        return aberturas[-1], None
    return None, (fechamentos[0] if fechamentos else None)


def _miolo_do_enfeite(linha):
    """Nome impresso entre << >> (verso de alguns RGs): vale só o que está entre as marcas. O que sobra fora delas é a
    moldura do documento lida como letras soltas (EE << NOME >> E), e só some quando é isso mesmo; se for um rótulo ou uma
    palavra de verdade (FILIACAO << NOME DO PAI >>) a linha fica inteira e é julgada inteira. Quando o OCR não leu uma das
    marcas (NUM NOME >>, onde o NUM é o << mal lido), tiram-se, do lado dessa marca, as palavras que não podem ser nome."""
    if not _decorada(linha):
        return linha
    abre, fecha = _marcas_do_enfeite(linha)
    miolo = linha[abre.end() if abre else 0:fecha.start() if fecha else len(linha)].split()
    fora = (linha[:abre.start()].split() if abre else []) + (linha[fecha.end():].split() if fecha else [])
    if not miolo or any(not _sobra_de_marca(t, miolo, fora_das_marcas=True) for t in fora):
        return linha
    for _ in range(2):
        if abre is None and len(miolo) >= 3 and _sobra_de_marca(miolo[0], miolo[1:]):
            miolo.pop(0)
        if fecha is None and len(miolo) >= 3 and _sobra_de_marca(miolo[-1], miolo[:-1]):
            miolo.pop()
    # Uma das duas marcas saiu como letra e a outra ficou só pela metade (<e NOME >>): a letra solta junto da marca
    # que sobrou não é nome. Só vale para UMA letra e com a marca pela metade ou colada nela; um nome nunca começa
    # nem termina por uma letra sozinha.
    if abre is not None and len(miolo) >= 3 and len(_letras(miolo[0])) == 1 and (
            len(abre.group()) == 1 or linha[abre.end():abre.end() + 1].strip()):
        miolo.pop(0)
    if fecha is not None and len(miolo) >= 3 and len(_letras(miolo[-1])) == 1 and (
            len(fecha.group()) == 1 or linha[fecha.start() - 1:fecha.start()].strip()):
        miolo.pop()
    return " ".join(miolo)


def _sem_enfeite(linha):
    tokens = _ENFEITE.sub(" ", _miolo_do_enfeite(linha)).split()
    while tokens and _resto_de_enfeite(tokens[0]):
        tokens.pop(0)
    while tokens and _resto_de_enfeite(tokens[-1]):
        tokens.pop()
    return " ".join(tokens)


def _plausivel(n):
    """Sanidade das palavras: texto muito embaralhado (sem vogal, consoantes demais, letra repetida) não é nome."""
    reais = [p for p in n.split() if p not in _PARTICULAS]
    curtas = [p for p in reais if len(p) <= 2]
    if len(curtas) * 2 > len(reais):
        return False
    soltas = [p for p in reais if len(re.sub(r"[^A-Z]", "", p)) == 1 and not p.endswith(".")]
    if len(soltas) > 1 or (soltas and sum(len(p) >= 3 for p in reais) < 2):
        return False  # letras soltas (A HABIL TACAO): uma só passa (inicial no meio do nome, ou o OCR partindo SOARES em SOARE S)
    if len(reais) >= 2 and re.sub(r"[^A-Z]", "", reais[-1]) in _UFS:
        return False  # cidade + estado (RECIFE PE, BELO HORIZONTE MG), não nome
    if re.search(r"[A-Z]{3,}-(?:%s)$" % "|".join(sorted(_UFS)), n):
        return False  # SURUBIM-PE
    for p in reais:
        letras = re.sub(r"[^A-Z]", "", p)
        if len(letras) >= 3 and not re.search(r"[AEIOUY]", letras):
            return False
        if re.search(r"[^AEIOUY\W\d]{5,}", letras) or re.search(r"(.)\1{2,}", letras):
            return False
    return True


def _parece_nome(linha):
    if _parece_nome_sem_lixo(linha):
        return True
    # Rótulo NOME estragado e colado no começo (N0MG Marcos Antonio da Silva): sem ele, a linha é um nome?
    inteira = _sem_enfeite(linha)
    sem_lixo, tirou = _sem_lixo_no_comeco(inteira)
    # A linha inteira não pode ser cabeçalho: IN5T TUTO DE IDENTFCAO PEDRO MELLO é o cabeçalho estragado, e o "lixo" do
    # começo (IN5T) é só o pedaço de INSTITUTO.
    return tirou and not _eh_cabecalho(_norm(inteira)) and _parece_nome_sem_lixo(sem_lixo)


def _parece_nome_sem_lixo(linha):
    n = _norm(_sem_enfeite(linha)).strip()
    sem_espaco = n.replace(" ", "")
    if len(n) < 8 or not sem_espaco:
        return False
    letras = sum(c.isalpha() or c in "'-" for c in sem_espaco)
    if letras / len(sem_espaco) < 0.9:
        return False
    palavras = n.split()
    if len(palavras) < 2 or not any(len(p) >= 3 for p in palavras):
        return False
    return not _eh_cabecalho(n) and _plausivel(n)


# Letras em que um nome (ou qualquer palavra) em português costuma terminar. Palavra curta que termina em outra
# consoante (MOMG, UNV) é pedaço de leitura, não nome.
_FINAIS_DE_NOME = set("AEIOUYLRSZMNXH")
# Letras que o OCR devolve ao ler o rótulo NOME estragado (N, O, M, E e as parecidas com elas). Palavra com qualquer
# outra letra (A, S, T, B, J...) não é o rótulo: é um nome mal lido, e esse não se joga fora.
_LETRAS_DO_ROTULO_NOME = set("NOMEHWUVQCGDFLIPRK")
# Nomes de verdade que fogem da regra acima (quase todos estrangeiros), para nunca serem tirados do começo do nome.
_NOMES_COM_FINAL_RARO = {"DAVID", "JACOB", "ISAAC", "MARK", "MARC", "JACK", "KURT", "BRAD", "FRED", "GREG", "TED",
                         "JEFF", "BOB", "ROB", "JOB", "SAID", "ERIC", "ERIK", "ERICK", "RICK", "NICK", "ALEC", "ZACK",
                         "MAIK", "DICK", "WANG", "PARK", "ADOLF", "ALEF", "ELIB", "RAUF", "SAAD", "ZAID", "ABED",
                         "RAED", "HUGH", "FAIZ"}
# Nomes de verdade a uma ou duas letras de distância de NOME (o rótulo): JOSE, ROSE, NOEL, NEMO.
_NOMES_PARECIDOS_COM_NOME = {"JOSE", "ROSE", "NOEL", "NEMO", "NOME"}


def _letras(token):
    return re.sub(r"[^A-Za-zÀ-ÿ]", "", token)


def _lixo_no_comeco_do_nome(primeiro, resto):
    """O rótulo NOME dos RGs é pequeno e fica na mesma linha do nome. Quando o OCR o lê estragado (MOMG, UNV, N0MG) ele
    não é reconhecido como rótulo e fica grudado no começo do nome.

    `primeiro` é a primeira palavra da linha e `resto` as demais. Para ser lixo, a primeira palavra:
      - tem até 5 caracteres e só letras que o rótulo NOME estragado costuma ter (nome mal lido, com A ou S, não é lixo);
      - e é uma palavra sem cara de palavra (sem vogal, ou terminada numa consoante em que nenhum nome termina), ou está
        em maiúsculas e parecida com NOME enquanto o resto vem em maiúsculas e minúsculas, ou tem dígito no lugar de
        letra e, lido como letra, fica parecida com NOME (N0MG).
    O resto tem de continuar sendo um nome, com pelo menos três palavras (um nome curto de verdade nunca perde a
    primeira), ou duas quando o estilo denuncia o lixo: primeira palavra em maiúsculas e resto em maiúsculas e
    minúsculas (MOMG Geraldo Freitas), ou dígito no lugar de letra."""
    primeiro = primeiro.strip(".,:;/-_|!'")
    letras = _letras(primeiro)
    if not letras or len(primeiro) > 5:
        return False
    reais = [t for t in resto if _norm(t) not in _PARTICULAS and len(_letras(t)) >= 3]
    if len(reais) < 2 or not _parece_nome_sem_lixo(" ".join(resto)):
        return False
    resto_misturado = not any(_letras(t).isupper() and len(_letras(t)) >= 3 for t in resto)
    com_digito = any(c.isdigit() for c in primeiro)
    estilo_de_rotulo = com_digito or (letras.isupper() and resto_misturado)
    if len(resto) < (2 if estilo_de_rotulo else 3):
        return False
    if com_digito:  # só se, lendo o dígito como a letra parecida, for quase NOME (N0MG): senão é cabeçalho estragado (D4TA)
        return _distancia(_norm(primeiro.translate(_COMO_LETRA)), "NOME", 2) <= 2
    n = _norm(letras)
    if len(n) < 3 or n in _NOMES_COM_FINAL_RARO or n in _PARTICULAS or not set(n) <= _LETRAS_DO_ROTULO_NOME:
        return False
    if not re.search(r"[AEIOUY]", n) or n[-1] not in _FINAIS_DE_NOME:
        return True
    return (letras.isupper() and resto_misturado and n not in _NOMES_PARECIDOS_COM_NOME
            and _distancia(n, "NOME", 2) <= 2)


def _minuscula_solta(token, outros):
    """Palavra curta em minúsculas (num, sam) colada a um nome impresso em maiúsculas: nenhum documento imprime assim,
    é leitura estragada (o << ou o >> que virou letras, uma sujeira da moldura)."""
    letras = _letras(token)
    grandes = [o for o in outros if len(_letras(o)) >= 3]
    return (2 <= len(letras) <= 5 and letras.islower() and _norm(letras) not in _PARTICULAS and len(grandes) >= 2
            and all(_letras(o).isupper() for o in grandes))


def _sem_lixo_no_comeco(texto):
    """(texto sem o lixo das pontas, se tirou alguma coisa). Tira até duas palavras do começo (o rótulo NOME pode sair
    partido) e uma minúscula solta em cada ponta."""
    palavras = texto.split()
    tirou = False
    for _ in range(2):
        if len(palavras) >= 3 and (_lixo_no_comeco_do_nome(palavras[0], palavras[1:])
                                   or _minuscula_solta(palavras[0], palavras[1:])):
            palavras.pop(0)
            tirou = True
    if len(palavras) >= 3 and _minuscula_solta(palavras[-1], palavras[:-1]):
        palavras.pop()
        tirou = True
    return " ".join(palavras), tirou


def _limpar_nome(texto):
    texto = _ROTULO_NOME_COLADO.sub("", _sem_enfeite(texto))  # rótulo lido junto com o nome
    texto = _sem_lixo_no_comeco(texto)[0]  # e o rótulo estragado (MOMG, UNV) que sobrou colado no nome
    texto = re.sub(r"[^A-Za-zÀ-ÿ'\- ]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip().upper()


def _estilo_misturado(linha):
    """O texto cru da linha mistura MAIÚSCULAS com palavras em minúsculas ou com letras maiúsculas e minúsculas
    embaralhadas (MARIANA AM TORTO sam, MaJMa)? Nome impresso no documento vem todo em maiúsculas (ou todo com
    inicial maiúscula), então isso é sinal de leitura estragada."""
    palavras = [p for p in re.findall(r"[A-Za-zÀ-ÿ]+", _sem_enfeite(linha)) if len(p) >= 2]
    maiusculas = sum(p.isupper() for p in palavras)
    baixas = sum(p.islower() and _norm(p) not in _PARTICULAS for p in palavras)
    embaralhadas = sum(not (p.isupper() or p.islower() or p.istitle()) for p in palavras)
    if embaralhadas:
        return True
    return maiusculas > 0 and baixas > 0 or (baixas > 0 and maiusculas == 0 and not any(p.istitle() for p in palavras))


def _eh_candidata(linha):
    return _parece_nome(linha) and not _OUTRO_NOME.search(_norm(linha))


def _distancia_da_filiacao(palavras):
    """Quão perto a linha está de conter FILIACAO (0 = exata, 1 ou 2 = com erro de leitura); None se não parece."""
    distancias = [_distancia(p.translate(_COMO_LETRA), "FILIACAO", 3) for p in palavras if _parece_filiacao(p)]
    distancias += [_distancia((a + b).translate(_COMO_LETRA), "FILIACAO", 3)
                   for a, b in zip(palavras, palavras[1:]) if _parece_filiacao_partida(a, b)]
    return min(distancias) if distancias else None


def _linha_da_filiacao(linhas):
    """Linha do rótulo FILIAÇÃO. Vale a que mais se parece com ele, não a primeira: o cabeçalho de alguns RGs traz
    IDENTIFICAÇÃO (INSTITUTO DE IDENTIFICAÇÃO), que o OCR estraga em FIGAÇÃO ou FICAÇÃO, parecidas com FILIAÇÃO. Se a
    linha parecida também tem outra palavra de cabeçalho e a leitura de FILIAÇÃO está pior que "uma letra trocada",
    é o cabeçalho, não o rótulo."""
    achadas = []
    for i, linha in enumerate(linhas):
        palavras = _palavras(_norm(linha))
        distancia = _distancia_da_filiacao(palavras)
        if distancia is None:
            continue
        outras = any(_palavra_de_cabecalho(p) and not _parece_filiacao(p) for p in palavras)
        if outras and distancia >= 2:
            continue
        achadas.append((outras, distancia, len(palavras), i))
    return min(achadas)[3] if achadas else None


# Pontos de cada pista de que uma linha, sem o rótulo NOME, é mesmo o nome do hóspede.
_PONTOS_ENFEITE = 5       # impressa entre << >>, como nos RGs que trazem o nome no verso
_PONTOS_ANTES_FILIACAO = 4  # é a última linha com cara de nome antes de FILIAÇÃO (depois vêm pai e mãe)
_PONTOS_REPETIDA = 3      # aparece de novo no documento (assinatura, nome impresso duas vezes)
_PONTOS_PRIMEIRA_DE_TRES = 2  # primeira de três linhas com cara de nome seguidas: nome, pai, mãe (FILIAÇÃO perdida)
_PONTOS_SOB_O_ROTULO = 4  # a linha de cima parece o rótulo NOME (NOME E SOBRENOME) lido com defeito
_LINHAS_ATE_FILIACAO = 5
_LINHAS_ATE_OS_PAIS = 4


def _parece_rotulo_nome(linha):
    """Linha curta que lembra o rótulo NOME / NOME E SOBRENOME mesmo estragado (MORE E SOR NOM, NOM E OBA NONE)."""
    n = _norm(_sem_enfeite(linha))
    palavras = _palavras(n)
    if not 1 <= len(palavras) <= 5 or any(c.isdigit() for c in n):
        return False
    return any(len(p) in (3, 4) and _distancia(p, "NOME", 1) <= 1 and p not in ("ROME", "COME", "HOME", "DOME", "TOME")
               for p in palavras[:2]) or any(len(p) >= 6 and _distancia(p, "SOBRENOME", 3) <= 3 for p in palavras)


def _nome_sem_rotulo(linhas):
    """Escolhe o nome quando o rótulo NOME não foi lido. Só aceita com pista real: sem nenhuma pista e com mais de
    uma linha possível, devolve None (melhor o hóspede digitar do que aparecer lixo como se fosse o nome)."""
    candidatas = [i for i, linha in enumerate(linhas) if _eh_candidata(linha)]
    filiacao = _linha_da_filiacao(linhas)
    if filiacao is not None:
        # As duas linhas com cara de nome logo depois de FILIAÇÃO são o pai e a mãe, nunca o hóspede.
        pais = [i for i in candidatas if filiacao < i <= filiacao + _LINHAS_ATE_OS_PAIS][:2]
        candidatas = [i for i in candidatas if i not in pais]
    if not candidatas:
        return None
    nomes = {i: _norm(_limpar_nome(linhas[i])) for i in candidatas}
    antes = [i for i in candidatas if filiacao is not None and i < filiacao]
    ultima_antes = antes[-1] if antes and filiacao - antes[-1] <= _LINHAS_ATE_FILIACAO else None
    pontos = {}
    for i in candidatas:
        p = 0
        if _decorada(linhas[i]):
            p += _PONTOS_ENFEITE
        if i == ultima_antes:
            p += _PONTOS_ANTES_FILIACAO
        if i > 0 and _parece_rotulo_nome(linhas[i - 1]):
            p += _PONTOS_SOB_O_ROTULO
        if filiacao is None:
            seguintes = [j for j in candidatas if i < j <= i + 3]
            if len(seguintes) >= 2 and all(b - a_ <= 2 for a_, b in zip([i] + seguintes, seguintes)):
                p += _PONTOS_PRIMEIRA_DE_TRES
        if any(j != i and _semelhanca(nomes[i], nomes[j]) >= 0.85 for j in candidatas):
            p += _PONTOS_REPETIDA
        pontos[i] = p
    # Linha com estilo estragado (minúsculas misturadas) só vale com pista; sem pista, perde para uma linha limpa.
    validas = [i for i in candidatas if pontos[i] > 0 or not _estilo_misturado(linhas[i])]
    if not validas:
        return None
    melhor = max(pontos[i] for i in validas)
    if melhor == 0 and len(validas) > 1:
        return None
    empatadas = [i for i in validas if pontos[i] == melhor]
    # Empate: a linha de leitura limpa vence a de estilo estragado. O cabeçalho mal lido (PoUCIA Civil De Peanambuco...) vem
    # antes do nome e empatava com ele na pista "primeira de três"; só depois, a que vem primeiro.
    escolhida = next((i for i in empatadas if not _estilo_misturado(linhas[i])), empatadas[0])
    return {"valor": _limpar_nome(linhas[escolhida]), "origem": "inferido"}


def _antes_do_proximo_rotulo(resto):
    """Corta o texto no primeiro rótulo colado depois do nome (NOME GABRIEL RAMOS FILIACAO ..., FELIPE DA SILVA
    IDENTIDADE, MARIA LIMA D4TA DE NASCIMENTO)."""
    palavras = resto.split()
    limpas = [_palavras(_norm(p)) for p in palavras]
    simples = [(l[0] if l else "") for l in limpas]
    corte = len(palavras)
    inicio_data = _inicio_do_rotulo_de_data(_palavras(_norm(resto)))
    if inicio_data is not None:  # posição em palavras de _palavras(), que coincide com a de split() na prática
        corte = min(corte, inicio_data)
    for i, t in enumerate(simples):
        if i >= 1 and t and (_palavra_de_cabecalho(t) or _parece_filiacao(t)
                             or (i + 1 < len(simples) and _parece_filiacao_partida(t, simples[i + 1]))):
            corte = min(corte, i)
            break
    return " ".join(palavras[:corte]) if corte >= 1 else resto


def _sem_sobra_do_rotulo(resto):
    """Tira do começo o que sobrou do rótulo (E SOBRENOME, ESOBRENOME, E OBA NOM, COMPLETO) quando o OCR o leu
    estragado. Devolve o que sobra (pode ser vazio: a linha era só o rótulo)."""
    palavras = resto.split()
    while palavras:
        n = _norm(palavras[0]).strip(":-/")
        proxima = _norm(palavras[1]).strip(":-/") if len(palavras) > 1 else ""
        if n and (_palavra_de_cabecalho(n) or (n in _PARTICULAS and _palavra_de_cabecalho(proxima))):
            palavras.pop(0)
            continue
        if n == "E":  # "NOME E SOBRENOME" com SOBRENOME partido ou comido (E OBA NOM, E SOB RENOME)
            for k in (3, 2, 1):
                junto = "".join(_norm(t) for t in palavras[1:1 + k])
                if len(palavras) > k and len(junto) >= 4 and _semelhanca(junto, "SOBRENOME") >= 0.6:
                    del palavras[:1 + k]
                    break
            else:
                break
            continue
        break
    return " ".join(palavras)


def _nome_do_rotulo(texto):
    """Nome que veio logo depois do rótulo NOME. Se o OCR deixou sinais de que estragou a leitura (pedaços de uma ou
    duas letras que não são DE/DA/DOS, número no meio), ele ainda é devolvido, mas como palpite para o hóspede conferir."""
    nome = _limpar_nome(texto)
    brutos, limpos = _ENFEITE.sub(" ", texto).split(), _sem_enfeite(texto).split()
    # Pedaços de letras que _sem_enfeite jogou fora nas pontas só são enfeite quando a linha tem << >>.
    jogados = [] if _decorada(texto) else [t for t in brutos if t not in limpos and any(c.isalpha() for c in t)]
    sem_rotulo = _ROTULO_NOME_COLADO.sub("", _sem_enfeite(texto))
    estragado = any(len(p) <= 2 and p not in _PARTICULAS and p.rstrip(".") not in ("JR", "SR") for p in nome.split()) \
        or any(c.isdigit() for c in _sem_enfeite(texto)) or bool(jogados) or _sem_lixo_no_comeco(sem_rotulo)[1]
    return {"valor": nome, "origem": "inferido" if estragado else "rotulo"}


def _linha_de_outro_rotulo(linha):
    n = _norm(_sem_enfeite(linha))
    palavras = _palavras(n)
    return _eh_cabecalho(n) or any(_parece_filiacao(p) for p in palavras)


def _nome_colado(linha):
    """Nome sem espaço entre as palavras (PEDROMOREIRA): serve, mas só como palpite para o hóspede conferir."""
    n = _norm(_sem_enfeite(linha)).strip()
    letras = re.sub(r"[^A-Z]", "", n)
    if " " in n or len(letras) < 10 or len(letras) != len(n) or _eh_cabecalho(n) or _parece_filiacao(n):
        return None
    return n if _plausivel(n) else None


def _achar_nome(linhas):
    colado = None
    for i, linha in enumerate(linhas):
        n = _norm(linha)
        m = _ROTULO_NOME.match(n)
        if not m or _NOME_DE_OUTRA_PESSOA.match(n[m.end():]):
            continue  # NOME SOCIAL, NOME DO PAI, NOME DA MAE: não é o do hóspede
        resto = linha[m.end():]
        if _parece_nome(resto) and _sem_sobra_do_rotulo(resto) == resto:
            return _nome_do_rotulo(resto)
        cortado = _antes_do_proximo_rotulo(resto)
        if cortado != resto and _parece_nome(cortado):
            return _nome_do_rotulo(cortado)
        sem_sobra = _sem_sobra_do_rotulo(resto)
        if sem_sobra != resto:
            for tentativa in (sem_sobra, _antes_do_proximo_rotulo(sem_sobra)):
                if _parece_nome(tentativa):
                    return _nome_do_rotulo(tentativa)
            resto = sem_sobra  # o que sobrou do rótulo não conta como "nome ilegível na mesma linha"
        if len(re.findall(r"[A-Za-zÀ-ÿ]{3,}", resto)) >= 2:
            continue  # o nome veio na mesma linha do rótulo, mas ilegível: a linha de baixo não é o nome
        for j in range(i + 1, min(i + 3, len(linhas))):
            if _parece_nome(linhas[j]):
                return _nome_do_rotulo(linhas[j])
            cortado = _antes_do_proximo_rotulo(_sem_enfeite(linhas[j]))
            if cortado != _sem_enfeite(linhas[j]) and _parece_nome(cortado):
                return _nome_do_rotulo(cortado)  # nome e rótulo da coluna ao lado, na mesma linha
            if _nome_colado(linhas[j]) and colado is None:
                colado = _nome_colado(linhas[j])
            if _linha_de_outro_rotulo(linhas[j]):
                break  # a linha de baixo já é outro rótulo: a linha do nome se perdeu, não adianta olhar mais longe
    achado = _nome_sem_rotulo(linhas)
    if achado is None and colado:
        return {"valor": colado, "origem": "inferido"}
    return achado


# ------------------------------------------------------ número do documento
_ROTULO_REGISTRO_CNH = re.compile(r"N\W{0,2}\s*REGISTRO|REGISTRO(?!\s+GERAL)|\bREG\b")
_ROTULO_RG = re.compile(r"REGISTRO\s+GERAL|\bRG\b|\bR\.G\.|DOC\w*\.?\s*(DE\s+)?IDENTIDADE|\bGERAL\b")
# Número de RG com o que o OCR faz com ele: letras no lugar de dígitos (85.8D5.122), vírgula no lugar de ponto,
# ponto perdido (6.684581). O dígito final é opcional (vários estados imprimem o RG sem ele) e pode ser X.
_NUM_RG = re.compile(r"(?<![0-9A-Za-z/])" + _D + r"[0-9OoQDIli|!ZzSsBGbT.,\-]{4,12}[0-9XxOoQDIli|!ZzSsBGbT]?(?![0-9/])")
# Formato típico de RG (12.345.678-9), mesmo que o OCR coloque espaço no lugar de um ponto, perca um deles ou troque
# letra por dígito. O dígito final é opcional (vários estados imprimem o RG sem ele) e pode ser X.
_RG_FORMATADO = re.compile(
    r"(?<![0-9.,])(" + _D + r"{1,2}) ?[.,]? ?(" + _D + r"{3}) ?[.,]? ?(" + _D + r"{3})(?:\s?-\s?([0-9XxOoIlSBZ])|([0-9Xx]))?(?![0-9])"
)


def _rgs_formatados(texto, exigir_pontuacao):
    """RGs no formato 12.345.678-9 achados no texto, já reescritos assim: [(valor, palpite)]."""
    achados = []
    for m in _RG_FORMATADO.finditer(texto):
        if (exigir_pontuacao and not re.search(r"[.,]", m.group(0))) or _parece_data(m.group(0)):
            continue
        g1, g2, g3 = m.group(1, 2, 3)
        lido = _ler_numero(g1 + g2 + g3)
        digito = m.group(4) or m.group(5)
        ultimo = _ler_numero("0" * 5 + digito) if digito else None  # o mesmo critério de letra por dígito (ou X)
        if lido is None:
            continue
        digitos, palpite = lido
        if len(digitos) != len(g1 + g2 + g3):  # sobrou separador: não é o formato esperado
            continue
        valor = f"{digitos[:len(g1)]}.{digitos[len(g1):len(g1) + 3]}.{digitos[len(g1) + 3:]}"
        if ultimo:
            valor += "-" + ultimo[0][-1]
            palpite = palpite or ultimo[1]
        achados.append((valor, palpite))
    return achados


def _ler_numero(texto, maximo_palpites=2):
    """Texto de número (RG) com letras no lugar de dígitos: (valor_limpo, palpite), ou None se não for número."""
    saida, palpite, escritos, trocadas = [], False, 0, 0
    for i, c in enumerate(texto):
        if c.isdigit():
            saida.append(c)
            escritos += 1
        elif c in ".-":
            saida.append(c)
        elif c == ",":
            saida.append(".")
        elif c in "Xx" and i == len(texto) - 1:
            saida.append("X")
        elif c in _PARECE_DIGITO:
            saida.append(_PARECE_DIGITO[c])
            trocadas += 1
            palpite = palpite or c not in _LETRA_SEGURA
        else:
            return None
    if escritos < 5 or trocadas > maximo_palpites:
        return None
    return "".join(saida).strip(".-"), palpite


def _parece_data(texto):
    return _DATA.search(texto) is not None or _DATA_TOLERANTE.search(texto) is not None


def _numero_do_rg_apos(linhas, i, m):
    for j in range(i, min(i + 3, len(linhas))):
        trecho = linhas[j][m.end():] if j == i else linhas[j]
        for valor, palpite in _rgs_formatados(trecho, exigir_pontuacao=False):
            if not cpf_valido(re.sub(r"\D", "", valor)):
                return valor, palpite
        for achado in _NUM_RG.finditer(trecho):
            lido = _ler_numero(achado.group())
            if lido is None or _parece_data(achado.group()):
                continue
            valor, palpite = lido
            digitos = re.sub(r"\D", "", valor)
            if cpf_valido(digitos) or len(digitos) < 5:
                continue  # número com cara de CPF não é o RG
            return valor, palpite
    return None


def _registro_da_cnh_apos(linhas, i, m, cpf):
    """Número de registro da CNH (11 dígitos) depois do rótulo, na mesma linha ou nas duas de baixo."""
    for j in range(i, min(i + 3, len(linhas))):
        trecho = linhas[j][m.end():] if j == i else linhas[j]
        for corrida in _corridas_de_digitos(trecho):
            if 9 <= len(corrida) <= 11 and sum(not era_letra for _, era_letra, _ in corrida) >= 8:
                digitos = "".join(d for d, _, _ in corrida)
                if cpf and digitos == cpf["valor"]:
                    continue
                return digitos, any(era_letra and c not in _LETRA_SEGURA for _, era_letra, c in corrida)
    return None


_FORMA_RG = re.compile(r"^\d{1,2}\.\d{3}\.\d{3}(-[\dXx])?$|^\d{7,10}$")


def _com_forma_conferida(achado):
    """Número lido com rótulo, mas fora da forma de um número de verdade (CNH que não tem 11 dígitos, RG sem os
    grupos de 3 dígitos): um dígito se perdeu, então vira palpite para o hóspede conferir."""
    if achado and achado["origem"] == "rotulo":
        valor = achado["valor"]
        if achado["tipo_numero"] == "REGISTRO_CNH" and len(re.sub(r"\D", "", valor)) != 11:
            achado["origem"] = "inferido"
        elif achado["tipo_numero"] == "RG" and not _FORMA_RG.match(valor):
            achado["origem"] = "inferido"
    return achado


def _achar_numero(linhas, tipo, cpf):
    return _com_forma_conferida(_achar_numero_bruto(linhas, tipo, cpf))


def _achar_numero_bruto(linhas, tipo, cpf):
    if tipo in ("CNH", "DESCONHECIDO"):
        for i, linha in enumerate(linhas):
            m = _ROTULO_REGISTRO_CNH.search(_norm(linha))
            if m and (lido := _registro_da_cnh_apos(linhas, i, m, cpf)):
                return {"valor": lido[0], "origem": "inferido" if lido[1] else "rotulo", "tipo_numero": "REGISTRO_CNH"}
    if tipo in ("RG", "CIN", "DESCONHECIDO"):
        for i, linha in enumerate(linhas):
            m = _ROTULO_RG.search(_norm(linha))
            if m and (lido := _numero_do_rg_apos(linhas, i, m)):
                return {"valor": lido[0], "origem": "inferido" if lido[1] else "rotulo", "tipo_numero": "RG"}
    if tipo in ("CNH", "DESCONHECIDO"):
        # OCR perdeu o rótulo: o número de registro é outro número de 9 a 11 dígitos.
        for linha in linhas:
            # Um RG com pontuação (11.102.602) ao lado de um pedaço de outro número também forma 11 dígitos, mas é o RG.
            digitos_de_rg = [re.sub(r"\D", "", v) for v, _ in _rgs_formatados(linha, exigir_pontuacao=True)]
            for corrida in _corridas_de_digitos(linha):
                if len(corrida) == 11 and sum(not era_letra for _, era_letra, _ in corrida) >= 9:
                    digitos = "".join(d for d, _, _ in corrida)
                    if any(rg in digitos for rg in digitos_de_rg):
                        continue
                    if not cpf or digitos != cpf["valor"]:
                        return {"valor": digitos, "origem": "inferido", "tipo_numero": "REGISTRO_CNH"}
    if tipo in ("RG", "DESCONHECIDO"):
        for linha in linhas:
            if _ROTULO_CPF.search(_norm(linha)):
                continue
            for valor, _ in _rgs_formatados(linha, exigir_pontuacao=True):
                if not cpf_valido(re.sub(r"\D", "", valor)):
                    return {"valor": valor, "origem": "inferido", "tipo_numero": "RG"}
    if tipo == "CIN" and cpf:
        # Na CIN o CPF é o número nacional de identificação.
        return {"valor": cpf["valor"], "origem": "inferido", "tipo_numero": "CPF"}
    return None


# --------------------------------------------------------------- principal
def extrair(linhas, hoje=None):
    """Recebe as linhas lidas pelo OCR e devolve campos, tipo e se precisa de revisão."""
    linhas = [l.strip() for l in linhas if l and l.strip()]
    tipo = detectar_tipo(linhas)
    cpf = _achar_cpf(linhas)
    campos = {
        "nome": _achar_nome(linhas),
        "cpf": cpf,
        "data_nascimento": _achar_nascimento(linhas, hoje),
        "numero_documento": _achar_numero(linhas, tipo, cpf),
    }
    motivos = []
    if tipo == "DESCONHECIDO":
        motivos.append("tipo de documento não reconhecido")
    for nome in CAMPOS:
        c = campos[nome]
        if c is None:
            motivos.append(f"{nome} não encontrado")
        elif c["origem"] == "inferido":
            motivos.append(f"{nome} inferido sem rótulo")
    if cpf and not cpf["valido"]:
        motivos.append("CPF com dígitos verificadores inválidos")
    return {
        "tipo_documento": tipo,
        "campos": {k: (v if v else {"valor": None, "origem": "ausente"}) for k, v in campos.items()},
        "precisa_revisao": bool(motivos),
        "motivos": motivos,
    }


def para_api(resultado):
    """Monta o corpo do POST /api/v1/guests. Campos ausentes ficam nulos para revisão."""
    c = resultado["campos"]
    tipo = "CNH" if resultado["tipo_documento"] == "CNH" else "RG"
    return {
        "fullName": c["nome"]["valor"],
        "cpf": c["cpf"]["valor"],
        "dateOfBirth": c["data_nascimento"]["valor"],
        "documentType": tipo,
        "documentNumber": c["numero_documento"]["valor"],
    }
