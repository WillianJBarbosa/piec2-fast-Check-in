package br.com.fastcheckin.domain.user;

/** Falha do cadastro pelo site, com o status HTTP que a API devolve (403 cadastro desativado, 409 já existe). */
public class SignupException extends RuntimeException {

    private final int status;

    public SignupException(int status, String message) {
        super(message);
        this.status = status;
    }

    public int getStatus() {
        return status;
    }
}
