# PMS simulado (M20)

API de mentira que faz o papel do sistema do hotel. Só biblioteca padrão do Python 3: não precisa instalar nada nem de internet.

```powershell
python app.py                          # http://127.0.0.1:8003
python -m unittest -v                  # 16 testes
```

Variáveis (opcionais): `PMS_PORT`, `PMS_HOST`, `PMS_API_KEY` (se definida, exige `X-Api-Key`), `PMS_FALHAS_INICIAIS` (responde 503 nos N primeiros envios, para demonstrar as tentativas da API).

| Rota | O que faz |
|---|---|
| `POST /api/v1/fnrh` | Recebe a FNRH. Exige `Idempotency-Key`. 201 com `{"recibo", "duplicado": false}`; o mesmo envio de novo devolve 200 com o mesmo recibo e `duplicado: true`. 422 se a mesma chave vier com corpo diferente (`CHAVE_REUTILIZADA`) ou faltar campo; 409 se a mesma FNRH vier com outra chave. |
| `GET /api/v1/fnrh` | Total e recibos (id da FNRH e horário; sem dados pessoais). |
| `DELETE /api/v1/fnrh` | Zera o estado, para ensaiar de novo. |
| `GET /health` | `{"status": "ok"}`, sem chave. |

Nada vai para disco e nenhum dado pessoal vai para o log; em memória ficam só recibo, id da FNRH, horário e um hash do corpo. Reiniciar o serviço zera tudo.
