package br.com.fastcheckin.domain.pms;

/** Situação do envio da FNRH confirmada ao PMS (sistema do hotel). */
public enum PmsStatus {
    /** Ainda não enviada. */
    NOT_SENT,
    /** O PMS recebeu e devolveu o recibo. */
    SENT,
    /** Todas as tentativas falharam ("erro de envio"); pode ser reenviada. */
    SEND_ERROR
}
