package br.com.fastcheckin.domain.pms;

/**
 * Falha no envio ao PMS, com o status HTTP que a API deve devolver e um código
 * estável. {@code retryable} diz se vale tentar de novo (rede, timeout, 5xx,
 * 429) ou se é uma recusa que repetir não resolve (chave inválida, dados
 * recusados). As mensagens nunca trazem dados pessoais.
 */
public class PmsException extends RuntimeException {

    private final int status;
    private final String code;
    private final boolean retryable;

    public PmsException(int status, String code, String message, boolean retryable) {
        super(message);
        this.status = status;
        this.code = code;
        this.retryable = retryable;
    }

    public int getStatus() {
        return status;
    }

    public String getCode() {
        return code;
    }

    public boolean isRetryable() {
        return retryable;
    }
}
