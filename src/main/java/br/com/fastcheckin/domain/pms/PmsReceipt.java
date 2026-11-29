package br.com.fastcheckin.domain.pms;

/** Resposta do PMS: o recibo e se ele já tinha recebido esse mesmo envio (repetição). */
public record PmsReceipt(String receipt, boolean duplicate) {
}
