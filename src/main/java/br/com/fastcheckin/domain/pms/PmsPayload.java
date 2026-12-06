package br.com.fastcheckin.domain.pms;

import br.com.fastcheckin.domain.fnrh.FnrhDetails;
import br.com.fastcheckin.domain.guest.GuestProfile;

import java.time.LocalDate;
import java.util.UUID;

/**
 * O que vai ao PMS: a FNRH confirmada, com a estadia e os dados do hóspede
 * (finalidade CHECKIN_FNRH, que o hóspede já consentiu). Existe só na memória
 * durante o envio: nunca é gravado nem registrado em log.
 *
 * <p>{@code profile} e {@code details} trazem os campos extras da FNRH completa
 * (sexo, contato, procedência, motivo da viagem etc.); quando vazios, nada disso
 * vai ao PMS e o envio fica igual ao de antes.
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
        String documentNumber,
        GuestProfile profile,
        FnrhDetails details
) {

    public PmsPayload {
        profile = profile == null ? GuestProfile.EMPTY : profile;
        details = details == null ? FnrhDetails.EMPTY : details;
    }

    /** Ficha só com os dados básicos (como era antes da ficha completa). */
    public PmsPayload(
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
        this(fnrhId, stayId, hotelId, arrivalDate, departureDate, fullName, cpf, dateOfBirth,
                documentType, documentNumber, GuestProfile.EMPTY, FnrhDetails.EMPTY);
    }
}
