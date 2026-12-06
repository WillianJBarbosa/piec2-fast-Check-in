package br.com.fastcheckin.domain.pms;

import br.com.fastcheckin.domain.fnrh.FnrhDetails;
import br.com.fastcheckin.domain.guest.GuestProfile;
import br.com.fastcheckin.domain.guest.Place;
import br.com.fastcheckin.domain.guest.Sex;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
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

/**
 * Campos extras da FNRH completa no envio ao PMS, contra um servidor local de mentira.
 * Só dados sintéticos.
 */
class HttpPmsClientFullFichaTest {

    private static final UUID FNRH_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
    private static final UUID STAY_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
    private static final UUID HOTEL_ID = UUID.fromString("33333333-3333-3333-3333-333333333333");

    private HttpServer server;
    private final ObjectMapper objectMapper = new ObjectMapper();
    private final AtomicReference<byte[]> receivedBody = new AtomicReference<>();

    @AfterEach
    void stopServer() {
        if (server != null) {
            server.stop(0);
            server = null;
        }
    }

    private static PmsPayload payload(GuestProfile profile, FnrhDetails details) {
        return new PmsPayload(FNRH_ID, STAY_ID, HOTEL_ID,
                LocalDate.of(2026, 12, 3), LocalDate.of(2026, 12, 5),
                "PESSOA DE TESTE", "11144477735", LocalDate.of(1985, 9, 3), "CNH", "TESTE-123",
                profile, details);
    }

    /** Sobe o PMS de mentira, envia e devolve o JSON que ele recebeu. */
    private JsonNode sendAndRead(PmsPayload payload) throws Exception {
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/api/v1/fnrh", (HttpExchange exchange) -> {
            try {
                receivedBody.set(exchange.getRequestBody().readAllBytes());
                byte[] out = "{\"recibo\":\"PMS-000001\",\"duplicado\":false}".getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().add("Content-Type", "application/json");
                exchange.sendResponseHeaders(201, out.length);
                try (OutputStream stream = exchange.getResponseBody()) {
                    stream.write(out);
                }
            } finally {
                exchange.close();
            }
        });
        server.start();
        HttpPmsClient client = new HttpPmsClient(
                objectMapper, "http://127.0.0.1:" + server.getAddress().getPort(), "", 2, 5);

        PmsReceipt receipt = client.send(payload, "fnrh-" + FNRH_ID);

        assertThat(receipt.receipt()).isEqualTo("PMS-000001");
        return objectMapper.readTree(receivedBody.get());
    }

    @Test
    void sendsTheFichaFieldsWhenFilled() throws Exception {
        GuestProfile profile = new GuestProfile(
                Sex.F, "Brasileira", "maria@example.com", "(11) 90000-1234", "SSP/SP", "13000-000",
                new Place("Brasil", "RJ", "Rio de Janeiro"),
                new Place("Brasil", null, "Recife"));
        FnrhDetails details = new FnrhDetails("101");

        JsonNode body = sendAndRead(payload(profile, details));
        JsonNode guest = body.path("hospede");

        // o que já existia continua igual
        assertThat(guest.path("nome").asText()).isEqualTo("PESSOA DE TESTE");
        assertThat(guest.path("cpf").asText()).isEqualTo("11144477735");
        assertThat(guest.path("documento_numero").asText()).isEqualTo("TESTE-123");
        // campos novos do hóspede
        assertThat(guest.path("documento_orgao").asText()).isEqualTo("SSP/SP");
        assertThat(guest.path("sexo").asText()).isEqualTo("F");
        assertThat(guest.path("nacionalidade").asText()).isEqualTo("Brasileira");
        assertThat(guest.path("email").asText()).isEqualTo("maria@example.com");
        assertThat(guest.path("telefone").asText()).isEqualTo("(11) 90000-1234");
        assertThat(guest.path("cep").asText()).isEqualTo("13000000");
        assertThat(guest.path("procedencia").path("cidade").asText()).isEqualTo("Rio de Janeiro");
        assertThat(guest.path("destino").path("cidade").asText()).isEqualTo("Recife");
        // lugar sem estado não leva a chave "estado"
        assertThat(guest.path("destino").has("estado")).isFalse();
        // o apartamento vai na raiz
        assertThat(body.path("uh").asText()).isEqualTo("101");
        // campos que a ficha não tem mais
        assertThat(guest.has("profissao")).isFalse();
        assertThat(guest.has("residencia")).isFalse();
        assertThat(body.has("motivo_viagem")).isFalse();
        assertThat(body.has("meio_transporte")).isFalse();
        assertThat(body.has("numero_hospedes")).isFalse();
    }

    @Test
    void sendsNoExtraKeysWhenTheFichaIsBasic() throws Exception {
        JsonNode body = sendAndRead(payload(GuestProfile.EMPTY, FnrhDetails.EMPTY));
        JsonNode guest = body.path("hospede");

        for (String key : new String[]{"documento_orgao", "sexo", "nacionalidade", "email",
                "telefone", "cep", "procedencia", "destino"}) {
            assertThat(guest.has(key)).isFalse();
        }
        assertThat(body.has("uh")).isFalse();
        assertThat(guest.path("nome").asText()).isEqualTo("PESSOA DE TESTE");
    }

    @Test
    void sendsOnlyTheFilledFieldsWhenTheFichaIsPartial() throws Exception {
        GuestProfile profile = new GuestProfile(Sex.O, null, null, null, null, null, null, null);

        JsonNode body = sendAndRead(payload(profile, FnrhDetails.EMPTY));

        assertThat(body.path("hospede").path("sexo").asText()).isEqualTo("O");
        assertThat(body.path("hospede").has("email")).isFalse();
        assertThat(body.path("hospede").has("cep")).isFalse();
        assertThat(body.has("uh")).isFalse();
    }

    @Test
    void theBasicConstructorStillWorks() throws Exception {
        PmsPayload basic = new PmsPayload(FNRH_ID, STAY_ID, HOTEL_ID,
                LocalDate.of(2026, 12, 3), LocalDate.of(2026, 12, 5),
                "PESSOA DE TESTE", "11144477735", LocalDate.of(1985, 9, 3), "CNH", "TESTE-123");

        assertThat(basic.profile()).isEqualTo(GuestProfile.EMPTY);
        assertThat(basic.details()).isEqualTo(FnrhDetails.EMPTY);
        assertThat(sendAndRead(basic).path("hospede").has("sexo")).isFalse();
    }
}
