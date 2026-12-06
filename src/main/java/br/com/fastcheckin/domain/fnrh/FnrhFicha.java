package br.com.fastcheckin.domain.fnrh;

import br.com.fastcheckin.domain.guest.GuestPersonalData;
import br.com.fastcheckin.domain.pms.PmsStatus;

import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

/**
 * A ficha FNRH completa, pronta para imprimir: dados da estadia e do hotel, a situação
 * da ficha e os dados pessoais do hóspede <b>sem máscara</b> (nome, CPF, documento e perfil).
 * Existe só na memória durante a resposta: nunca é gravada nem vai para log.
 */
public record FnrhFicha(
        UUID id,
        FnrhStatus status,
        PmsStatus pmsStatus,
        Instant createdAt,
        String hotelName,
        LocalDate arrivalDate,
        LocalDate departureDate,
        String unitNumber,
        GuestPersonalData personalData
) {
}
