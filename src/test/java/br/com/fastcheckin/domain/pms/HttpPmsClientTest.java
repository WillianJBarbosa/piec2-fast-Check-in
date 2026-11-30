package br.com.fastcheckin.domain.pms;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicReference;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/** Cliente HTTP do PMS contra um servidor local de mentira. Só dados sintéticos. */
class HttpPmsClientTest {

    private static final PmsPayload PAYLOAD = new PmsPayload(
            UUID.fromString("11111111-1111-1111-1111-111111111111"),
            UUID.fromString("22222222-2222-2222-2222-222222222222"),
            UUID.fromString("33333333-3333-3333-3333-333333333333"),
            LocalDate.of(2026, 12, 3), LocalDate.of(2026, 12, 5),
            "PESSOA DE TESTE", "11144477735", LocalDate.of(1985, 9, 3), "CNH", "TESTE-123");

    private static final String KEY = "fnrh-" + PAYLOAD.fnrhId();

    private HttpServer server;
    private final ObjectMapper objectMapper = new ObjectMapper();
    private final AtomicReference<String> receivedKey = new AtomicReference<>();
    private final AtomicReference<String> receivedApiKey = new AtomicReference<>();
    private final AtomicReference<String> receivedType = new AtomicReference<>();
    private final AtomicReference<String> receivedPath = new AtomicReference<>();
    private final AtomicReference<byte[]> receivedBody = new AtomicReference<>();

    @AfterEach
    void stopServer() {
        if (server != null) {
            server.stop(0);
            server = null;
        }
    }

    private void start(int status, String body, long delayMillis) throws IOException {
        HttpHandler handler = (HttpExchange exchange) -> {
            try {
                receivedKey.set(exchange.getRequestHeaders().getFirst("Idempotency-Key"));
                receivedApiKey.set(exchange.getRequestHeaders().getFirst("X-Api-Key"));
                receivedType.set(exchange.getRequestHeaders().getFirst("Content-Type"));
                receivedPath.set(exchange.getRequestURI().getPath());
                receivedBody.set(exchange.getRequestBody().readAllBytes());
                if (delayMillis > 0) {
                    Thread.sleep(delayMillis);
                }
                byte[] out = body.getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().add("Content-Type", "application/json");
                exchange.sendResponseHeaders(status, out.length);
                try (OutputStream stream = exchange.getResponseBody()) {
                    stream.write(out);
                }
            } catch (Exception ignored) {
                // o cliente pode ter desistido (teste de timeout)
            } finally {
                exchange.close();
            }
        };
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/api/v1/fnrh", handler);
        server.start();
    }

    private void start(int status, String body) throws IOException {
        start(status, body, 0);
    }

    private HttpPmsClient client(String apiKey, long timeoutSeconds) {
        return new HttpPmsClient(
                objectMapper,
                "http://127.0.0.1:" + server.getAddress().getPort() + "/",
                apiKey,
                2,
                timeoutSeconds
        );
    }

    private PmsException failureOf(int status) throws IOException {
        start(status, "{\"codigo\":\"X\",\"mensagem\":\"detalhe interno\"}");
        return org.junit.jupiter.api.Assertions.assertThrows(PmsException.class,
                () -> client("", 5).send(PAYLOAD, KEY));
    }

    @Test
    void sendsThePayloadWithIdempotencyKeyAndApiKey() throws Exception {
        start(201, "{\"recibo\":\"PMS-000001\",\"duplicado\":false}");

        PmsReceipt receipt = client("segredo", 5).send(PAYLOAD, KEY);

        assertThat(receipt.receipt()).isEqualTo("PMS-000001");
        assertThat(receipt.duplicate()).isFalse();
        assertThat(receivedPath.get()).isEqualTo("/api/v1/fnrh");
        assertThat(receivedKey.get()).isEqualTo(KEY);
        assertThat(receivedApiKey.get()).isEqualTo("segredo");
        assertThat(receivedType.get()).isEqualTo("application/json");
        JsonNode body = objectMapper.readTree(receivedBody.get());
        assertThat(body.path("fnrh_id").asText()).isEqualTo(PAYLOAD.fnrhId().toString());
        assertThat(body.path("estadia_id").asText()).isEqualTo(PAYLOAD.stayId().toString());
        assertThat(body.path("hotel_id").asText()).isEqualTo(PAYLOAD.hotelId().toString());
        assertThat(body.path("entrada").asText()).isEqualTo("2026-12-03");
        assertThat(body.path("saida").asText()).isEqualTo("2026-12-05");
        assertThat(body.path("hospede").path("nome").asText()).isEqualTo("PESSOA DE TESTE");
        assertThat(body.path("hospede").path("cpf").asText()).isEqualTo("11144477735");
        assertThat(body.path("hospede").path("data_nascimento").asText()).isEqualTo("1985-09-03");
        assertThat(body.path("hospede").path("documento_tipo").asText()).isEqualTo("CNH");
        assertThat(body.path("hospede").path("documento_numero").asText()).isEqualTo("TESTE-123");
    }

    @Test
    void aRepeatedSendIsFlaggedAsDuplicate() throws Exception {
        start(200, "{\"recibo\":\"PMS-000001\",\"duplicado\":true}");

        PmsReceipt receipt = client("", 5).send(PAYLOAD, KEY);

        assertThat(receipt.receipt()).isEqualTo("PMS-000001");
        assertThat(receipt.duplicate()).isTrue();
    }

    @Test
    void withoutApiKeyNoHeaderIsSent() throws Exception {
        start(201, "{\"recibo\":\"PMS-000001\",\"duplicado\":false}");

        client("", 5).send(PAYLOAD, KEY);

        assertThat(receivedApiKey.get()).isNull();
    }

    @Test
    void unavailableAndOverloadedAreRetryable() throws Exception {
        PmsException unavailable = failureOf(503);
        assertThat(unavailable.getCode()).isEqualTo("PMS_INDISPONIVEL");
        assertThat(unavailable.getStatus()).isEqualTo(503);
        assertThat(unavailable.isRetryable()).isTrue();
        stopServer();

        PmsException overloaded = failureOf(429);
        assertThat(overloaded.getCode()).isEqualTo("PMS_INDISPONIVEL");
        assertThat(overloaded.isRetryable()).isTrue();
    }

    @Test
    void serverErrorIsRetryable() throws Exception {
        PmsException failure = failureOf(500);

        assertThat(failure.getCode()).isEqualTo("PMS_ERRO");
        assertThat(failure.getStatus()).isEqualTo(502);
        assertThat(failure.isRetryable()).isTrue();
    }

    @Test
    void refusalIsNotRetryableAndDoesNotEchoTheBody() throws Exception {
        PmsException failure = failureOf(422);

        assertThat(failure.getCode()).isEqualTo("PMS_RECUSOU");
        assertThat(failure.getStatus()).isEqualTo(502);
        assertThat(failure.isRetryable()).isFalse();
        assertThat(failure.getMessage()).doesNotContain("detalhe interno");
    }

    @Test
    void invalidApiKeyIsNotRetryable() throws Exception {
        PmsException failure = failureOf(401);

        assertThat(failure.getCode()).isEqualTo("PMS_NAO_AUTORIZADO");
        assertThat(failure.isRetryable()).isFalse();
    }

    @Test
    void timeoutIsRetryable() throws Exception {
        start(201, "{\"recibo\":\"PMS-000001\"}", 2500);

        assertThatThrownBy(() -> client("", 1).send(PAYLOAD, KEY))
                .isInstanceOfSatisfying(PmsException.class, exception -> {
                    assertThat(exception.getCode()).isEqualTo("PMS_DEMOROU");
                    assertThat(exception.getStatus()).isEqualTo(504);
                    assertThat(exception.isRetryable()).isTrue();
                });
    }

    @Test
    void unreachableServerIsRetryable() throws Exception {
        start(201, "{}");
        HttpPmsClient client = client("", 5);
        stopServer();

        assertThatThrownBy(() -> client.send(PAYLOAD, KEY))
                .isInstanceOfSatisfying(PmsException.class, exception -> {
                    assertThat(exception.getCode()).isEqualTo("PMS_INDISPONIVEL");
                    assertThat(exception.isRetryable()).isTrue();
                });
    }

    @Test
    void unreadableOrIncompleteSuccessResponseIsNotRetryable() throws Exception {
        start(201, "isto nao e json");
        assertThatThrownBy(() -> client("", 5).send(PAYLOAD, KEY))
                .isInstanceOfSatisfying(PmsException.class, exception -> {
                    assertThat(exception.getCode()).isEqualTo("PMS_RESPOSTA_INVALIDA");
                    assertThat(exception.isRetryable()).isFalse();
                });
        stopServer();

        start(201, "{\"duplicado\":false}");
        assertThatThrownBy(() -> client("", 5).send(PAYLOAD, KEY))
                .isInstanceOfSatisfying(PmsException.class,
                        exception -> assertThat(exception.getCode()).isEqualTo("PMS_RESPOSTA_INVALIDA"));
    }
}
