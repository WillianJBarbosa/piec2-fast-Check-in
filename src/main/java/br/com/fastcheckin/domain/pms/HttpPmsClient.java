package br.com.fastcheckin.domain.pms;

import br.com.fastcheckin.domain.guest.GuestProfile;
import br.com.fastcheckin.domain.guest.Place;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpConnectTimeoutException;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpTimeoutException;
import java.time.Duration;

/**
 * Cliente HTTP do PMS (POST /api/v1/fnrh com o cabeçalho Idempotency-Key). Não
 * registra o corpo nem dados do hóspede: só o tipo da falha.
 */
@Component
public class HttpPmsClient implements PmsClient {

    private static final Logger log = LoggerFactory.getLogger(HttpPmsClient.class);

    private final HttpClient httpClient;
    private final ObjectMapper objectMapper;
    private final String baseUrl;
    private final String apiKey;
    private final Duration timeout;

    public HttpPmsClient(
            ObjectMapper objectMapper,
            @Value("${app.pms.url:http://127.0.0.1:8003}") String url,
            @Value("${app.pms.api-key:}") String apiKey,
            @Value("${app.pms.connect-timeout-seconds:3}") long connectTimeoutSeconds,
            @Value("${app.pms.timeout-seconds:10}") long timeoutSeconds
    ) {
        this.objectMapper = objectMapper;
        this.baseUrl = url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
        this.apiKey = apiKey == null ? "" : apiKey;
        this.timeout = Duration.ofSeconds(timeoutSeconds);
        this.httpClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(connectTimeoutSeconds))
                .build();
    }

    @Override
    public PmsReceipt send(PmsPayload payload, String idempotencyKey) {
        byte[] body;
        try {
            body = objectMapper.writeValueAsBytes(toJson(payload));
        } catch (IOException exception) {
            throw new PmsException(500, "PMS_ERRO", "Não foi possível montar o envio ao PMS.", false);
        }

        HttpRequest.Builder builder = HttpRequest.newBuilder(URI.create(baseUrl + "/api/v1/fnrh"))
                .timeout(timeout)
                .header("Content-Type", "application/json")
                .header("Idempotency-Key", idempotencyKey)
                .POST(HttpRequest.BodyPublishers.ofByteArray(body));
        if (!apiKey.isBlank()) {
            builder.header("X-Api-Key", apiKey);
        }

        HttpResponse<byte[]> response;
        try {
            response = httpClient.send(builder.build(), HttpResponse.BodyHandlers.ofByteArray());
        } catch (HttpConnectTimeoutException exception) {
            log.warn("PMS não respondeu à conexão a tempo");
            throw unavailable();
        } catch (HttpTimeoutException exception) {
            log.warn("PMS demorou mais que o limite para responder");
            // pode ter recebido: repetir com a mesma chave é seguro
            throw new PmsException(504, "PMS_DEMOROU", "O PMS demorou demais para responder.", true);
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            throw unavailable();
        } catch (IOException exception) {
            log.warn("PMS inacessível ({})", exception.getClass().getSimpleName());
            throw unavailable();
        }

        int status = response.statusCode();
        if (status == 200 || status == 201) {
            return parse(response.body());
        }
        log.warn("PMS respondeu {}", status);
        throw fromErrorStatus(status);
    }

    private ObjectNode toJson(PmsPayload payload) {
        ObjectNode root = objectMapper.createObjectNode();
        root.put("fnrh_id", payload.fnrhId().toString());
        root.put("estadia_id", payload.stayId().toString());
        root.put("hotel_id", payload.hotelId().toString());
        root.put("entrada", payload.arrivalDate().toString());
        root.put("saida", payload.departureDate().toString());
        ObjectNode guest = root.putObject("hospede");
        guest.put("nome", payload.fullName());
        guest.put("cpf", payload.cpf());
        guest.put("data_nascimento", payload.dateOfBirth().toString());
        guest.put("documento_tipo", payload.documentType());
        guest.put("documento_numero", payload.documentNumber());

        // Campos extras da FNRH completa: só vão ao PMS os que foram preenchidos.
        GuestProfile profile = payload.profile();
        putIfPresent(guest, "documento_orgao", profile.documentIssuer());
        putIfPresent(guest, "sexo", profile.sex() == null ? null : profile.sex().name());
        putIfPresent(guest, "nacionalidade", profile.nationality());
        putIfPresent(guest, "email", profile.email());
        putIfPresent(guest, "telefone", profile.phone());
        putIfPresent(guest, "cep", profile.postalCode());
        putPlace(guest, "procedencia", profile.origin());
        putPlace(guest, "destino", profile.destination());

        putIfPresent(root, "uh", payload.details().unitNumber());
        return root;
    }

    private static void putIfPresent(ObjectNode node, String key, String value) {
        if (value != null && !value.isBlank()) {
            node.put(key, value);
        }
    }

    private static void putPlace(ObjectNode parent, String key, Place place) {
        if (place == null || !place.hasAnyData()) {
            return;
        }
        ObjectNode node = parent.putObject(key);
        putIfPresent(node, "pais", place.country());
        putIfPresent(node, "estado", place.state());
        putIfPresent(node, "cidade", place.city());
    }

    private PmsReceipt parse(byte[] body) {
        try {
            JsonNode root = objectMapper.readTree(body);
            String receipt = root.path("recibo").asText("");
            if (receipt.isBlank()) {
                throw new PmsException(502, "PMS_RESPOSTA_INVALIDA",
                        "O PMS respondeu sem o recibo do envio.", false);
            }
            return new PmsReceipt(receipt, root.path("duplicado").asBoolean(false));
        } catch (IOException exception) {
            throw new PmsException(502, "PMS_RESPOSTA_INVALIDA",
                    "O PMS devolveu uma resposta que não consegui entender.", false);
        }
    }

    private static PmsException fromErrorStatus(int status) {
        return switch (status) {
            case 401, 403 -> new PmsException(502, "PMS_NAO_AUTORIZADO",
                    "A API não conseguiu se autenticar no PMS. Avise o administrador.", false);
            case 400, 409, 413, 422 -> new PmsException(502, "PMS_RECUSOU",
                    "O PMS recusou o envio. Repetir não resolve: confira os dados da FNRH.", false);
            case 429, 503 -> unavailable();
            default -> status >= 500
                    ? new PmsException(502, "PMS_ERRO", "O PMS falhou ao receber o envio.", true)
                    : new PmsException(502, "PMS_RECUSOU", "O PMS recusou o envio.", false);
        };
    }

    private static PmsException unavailable() {
        return new PmsException(503, "PMS_INDISPONIVEL", "O PMS não está disponível no momento.", true);
    }
}
