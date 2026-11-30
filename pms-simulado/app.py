"""PMS simulado (M20): uma API de mentira que faz o papel do sistema do hotel.

Recebe a FNRH confirmada em POST /api/v1/fnrh e devolve um recibo. Usa o
cabecalho Idempotency-Key: o mesmo envio repetido devolve o mesmo recibo e NAO
conta duas vezes. So usa a biblioteca padrao do Python (roda sem internet).

Nada e gravado em disco e nenhum dado pessoal vai para o log: em memoria
ficam so o recibo, o id da FNRH, o horario e um hash do corpo.

Variaveis de ambiente (todas opcionais):
  PMS_PORT             porta (padrao 8003)
  PMS_HOST             endereco (padrao 127.0.0.1)
  PMS_API_KEY          se definida, exige X-Api-Key igual a ela
  PMS_FALHAS_INICIAIS  responde 503 nos N primeiros envios (para demonstrar as tentativas)
"""
import hashlib
import hmac
import json
import os
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LIMITE_CORPO = 64 * 1024
CAMPOS_OBRIGATORIOS = (
    "fnrh_id", "estadia_id", "hotel_id", "entrada", "saida",
    "hospede.nome", "hospede.cpf", "hospede.documento_numero",
)


def _agora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _campo(dados, caminho):
    atual = dados
    for parte in caminho.split("."):
        if not isinstance(atual, dict) or parte not in atual:
            return None
        atual = atual[parte]
    return atual


class PmsSimulado:
    """Regras do PMS, sem HTTP: facil de testar."""

    def __init__(self, api_key="", falhas_iniciais=0):
        self.api_key = api_key or ""
        self.falhas_restantes = max(0, int(falhas_iniciais))
        self._trava = threading.Lock()
        self._por_chave = {}   # chave de idempotencia -> {hash, recibo}
        self._por_fnrh = {}    # fnrh_id -> chave que o registrou
        self._recibos = []     # [{recibo, fnrh_id, recebido_em}]

    def autorizado(self, chave_recebida):
        if not self.api_key:
            return True
        return hmac.compare_digest(self.api_key, chave_recebida or "")

    def receber(self, chave_idempotencia, corpo):
        """Devolve (status HTTP, dict). `corpo` sao os bytes do JSON recebido."""
        if not chave_idempotencia or not chave_idempotencia.strip():
            return 400, _erro("CHAVE_AUSENTE", "O cabecalho Idempotency-Key e obrigatorio.")
        chave = chave_idempotencia.strip()
        try:
            dados = json.loads(corpo.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return 400, _erro("JSON_INVALIDO", "O corpo nao e um JSON valido.")
        if not isinstance(dados, dict):
            return 400, _erro("JSON_INVALIDO", "O corpo precisa ser um objeto JSON.")
        for caminho in CAMPOS_OBRIGATORIOS:
            valor = _campo(dados, caminho)
            if valor is None or (isinstance(valor, str) and not valor.strip()):
                return 422, _erro("CAMPO_OBRIGATORIO", f"Campo obrigatorio ausente: {caminho}")

        impressao = hashlib.sha256(corpo).hexdigest()
        fnrh_id = str(dados["fnrh_id"])
        with self._trava:
            if self.falhas_restantes > 0:
                self.falhas_restantes -= 1
                return 503, _erro("PMS_INDISPONIVEL", "Falha simulada do PMS. Tente de novo.")

            existente = self._por_chave.get(chave)
            if existente is not None:
                if existente["hash"] != impressao:
                    return 422, _erro("CHAVE_REUTILIZADA",
                                      "Essa Idempotency-Key ja foi usada com um corpo diferente.")
                return 200, {"recibo": existente["recibo"], "duplicado": True}

            if fnrh_id in self._por_fnrh:
                return 409, _erro("FNRH_DUPLICADA", "Essa FNRH ja foi recebida com outra chave.")

            recibo = f"PMS-{len(self._recibos) + 1:06d}"
            self._por_chave[chave] = {"hash": impressao, "recibo": recibo}
            self._por_fnrh[fnrh_id] = chave
            self._recibos.append({"recibo": recibo, "fnrh_id": fnrh_id, "recebido_em": _agora()})
            return 201, {"recibo": recibo, "duplicado": False}

    def listar(self):
        with self._trava:
            return {"total": len(self._recibos), "recibos": list(self._recibos)}

    def limpar(self):
        with self._trava:
            self._por_chave.clear()
            self._por_fnrh.clear()
            self._recibos.clear()


def _erro(codigo, mensagem):
    return {"codigo": codigo, "mensagem": mensagem}


def criar_servidor(pms, host="127.0.0.1", porta=8003):
    class Handler(BaseHTTPRequestHandler):
        server_version = "PmsSimulado/1.0"

        def log_message(self, formato, *args):  # sem log de corpo, so metodo e status
            print(f"{self.command} {self.path.split('?')[0]} -> {args[1] if len(args) > 1 else ''}", flush=True)

        def _responder(self, status, dados):
            corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _liberado(self):
            if pms.autorizado(self.headers.get("X-Api-Key")):
                return True
            self._responder(401, _erro("NAO_AUTORIZADO", "Chave de API ausente ou invalida."))
            return False

        def do_GET(self):
            caminho = self.path.split("?")[0].rstrip("/")
            if caminho == "/health":
                return self._responder(200, {"status": "ok"})
            if caminho == "/api/v1/fnrh":
                if self._liberado():
                    self._responder(200, pms.listar())
                return
            self._responder(404, _erro("NAO_ENCONTRADO", "Rota inexistente."))

        def do_DELETE(self):  # zera o estado entre ensaios da demonstracao
            if self.path.split("?")[0].rstrip("/") == "/api/v1/fnrh":
                if self._liberado():
                    pms.limpar()
                    self._responder(200, pms.listar())
                return
            self._responder(404, _erro("NAO_ENCONTRADO", "Rota inexistente."))

        def do_POST(self):
            if self.path.split("?")[0].rstrip("/") != "/api/v1/fnrh":
                return self._responder(404, _erro("NAO_ENCONTRADO", "Rota inexistente."))
            if not self._liberado():
                return
            try:
                tamanho = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                tamanho = -1
            if tamanho < 0 or tamanho > LIMITE_CORPO:
                return self._responder(413, _erro("CORPO_GRANDE_DEMAIS", "Corpo ausente ou grande demais."))
            corpo = self.rfile.read(tamanho)
            status, dados = pms.receber(self.headers.get("Idempotency-Key"), corpo)
            self._responder(status, dados)

    return ThreadingHTTPServer((host, porta), Handler)


def main():
    pms = PmsSimulado(os.environ.get("PMS_API_KEY", ""), os.environ.get("PMS_FALHAS_INICIAIS", "0"))
    host = os.environ.get("PMS_HOST", "127.0.0.1")
    porta = int(os.environ.get("PMS_PORT", "8003"))
    servidor = criar_servidor(pms, host, porta)
    print(f"PMS simulado em http://{host}:{porta} "
          f"(chave {'exigida' if pms.api_key else 'nao exigida'}, falhas iniciais: {pms.falhas_restantes})", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
