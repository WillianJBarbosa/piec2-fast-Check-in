package br.com.fastcheckin.domain.pms;

/** Porta de saída para o PMS. A implementação real fala HTTP; os testes usam um dublê. */
public interface PmsClient {

    /**
     * Envia a FNRH. A mesma {@code idempotencyKey} em envios repetidos faz o PMS
     * devolver o mesmo recibo sem registrar de novo.
     *
     * @throws PmsException quando o envio falha (veja {@link PmsException#isRetryable()})
     */
    PmsReceipt send(PmsPayload payload, String idempotencyKey);
}
