package br.com.fastcheckin.domain.pms;

import br.com.fastcheckin.domain.fnrh.FnrhRegistration;
import br.com.fastcheckin.domain.fnrh.FnrhRegistrationService;
import br.com.fastcheckin.domain.fnrh.FnrhStatus;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.UUID;

/**
 * Envia ao PMS a FNRH confirmada. Não é transacional de propósito: a chamada
 * HTTP não deve segurar uma transação. O resultado (enviada ou erro de envio) é
 * gravado por {@link FnrhRegistrationService}.
 *
 * Idempotência: a chave é fixa por FNRH ({@code fnrh-<id>}), então tentativas e
 * reenvios chegam ao PMS com a mesma chave e ele registra uma única vez. Uma
 * FNRH já marcada como enviada não é enviada de novo.
 */
@Service
public class PmsDispatchService {

    private static final Logger log = LoggerFactory.getLogger(PmsDispatchService.class);

    private final FnrhRegistrationService fnrhRegistrationService;
    private final PmsClient pmsClient;
    private final int maxAttempts;
    private final long retryDelayMillis;

    public PmsDispatchService(
            FnrhRegistrationService fnrhRegistrationService,
            PmsClient pmsClient,
            @Value("${app.pms.max-attempts:3}") int maxAttempts,
            @Value("${app.pms.retry-delay-millis:500}") long retryDelayMillis
    ) {
        this.fnrhRegistrationService = fnrhRegistrationService;
        this.pmsClient = pmsClient;
        this.maxAttempts = Math.max(1, maxAttempts);
        this.retryDelayMillis = Math.max(0, retryDelayMillis);
    }

    public static String idempotencyKey(UUID fnrhId) {
        return "fnrh-" + fnrhId;
    }

    public FnrhRegistration send(UUID fnrhId) {
        FnrhRegistration registration = fnrhRegistrationService.get(fnrhId); // 404 se não existir
        if (registration.getStatus() != FnrhStatus.CONFIRMED) {
            throw new PmsException(409, "FNRH_NAO_CONFIRMADA",
                    "Só uma FNRH confirmada pode ser enviada ao PMS.", false);
        }
        if (registration.getPmsStatus() == PmsStatus.SENT) {
            return registration; // já entregue: não repete o envio
        }

        PmsPayload payload = fnrhRegistrationService.pmsPayload(fnrhId);
        String key = idempotencyKey(fnrhId);

        PmsException lastFailure = null;
        int attempts = 0;
        while (attempts < maxAttempts) {
            attempts++;
            try {
                pmsClient.send(payload, key);
                return fnrhRegistrationService.recordPmsSent(fnrhId, attempts);
            } catch (PmsException exception) {
                lastFailure = exception;
                if (!exception.isRetryable()) {
                    break;
                }
                log.warn("Envio da FNRH {} ao PMS falhou (tentativa {} de {}): {}",
                        fnrhId, attempts, maxAttempts, exception.getCode());
                if (attempts < maxAttempts) {
                    pause(retryDelayMillis * attempts);
                }
            }
        }

        fnrhRegistrationService.recordPmsError(fnrhId, attempts);
        throw lastFailure;
    }

    private static void pause(long millis) {
        if (millis <= 0) {
            return;
        }
        try {
            Thread.sleep(millis);
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
        }
    }
}
