package br.com.fastcheckin.domain.pms;

import java.time.LocalDate;
import java.util.UUID;

/**
 * O que vai ao PMS: a FNRH confirmada, com a estadia e os dados do hóspede
 * (finalidade CHECKIN_FNRH, que o hóspede já consentiu). Existe só na memória
 * durante o envio: nunca é gravado nem registrado em log.
 */
public record PmsPayload(
        UUID fnrhId,
        UUID stayId,
        UUID hotelId,
        LocalDate arrivalDate,
        LocalDate departureDate,
        String fullName,
        String cpf,
        LocalDate dateOfBirth,
        String documentType,
        String documentNumber
) {
}
