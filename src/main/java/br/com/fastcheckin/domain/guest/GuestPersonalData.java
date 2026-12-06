package br.com.fastcheckin.domain.guest;

import com.fasterxml.jackson.annotation.JsonCreator;

import java.time.LocalDate;

public record GuestPersonalData(
        String fullName,
        String cpf,
        LocalDate dateOfBirth,
        DocumentType documentType,
        String documentNumber,
        GuestProfile profile
) {
    /**
     * O {@code profile} guarda os dados extras da FNRH completa. Hóspedes gravados antes
     * dele (JSON cifrado sem o campo) chegam aqui com {@code profile} nulo e ficam com o
     * perfil vazio; o {@code @JsonCreator} deixa claro que a leitura usa este construtor.
     */
    @JsonCreator
    public GuestPersonalData {
        if (fullName == null || fullName.isBlank()) {
            throw new IllegalArgumentException("O nome do hóspede é obrigatório.");
        }
        if (cpf == null || cpf.isBlank()) {
            throw new IllegalArgumentException("O CPF do hóspede é obrigatório.");
        }
        if (dateOfBirth == null) {
            throw new IllegalArgumentException("A data de nascimento do hóspede é obrigatória.");
        }
        if (documentType == null) {
            throw new IllegalArgumentException("O tipo do documento é obrigatório.");
        }
        if (documentNumber == null || documentNumber.isBlank()) {
            throw new IllegalArgumentException("O número do documento é obrigatório.");
        }
        profile = profile == null ? GuestProfile.EMPTY : profile;
    }

    /** Dados básicos, sem o perfil da FNRH completa (como era antes). */
    public GuestPersonalData(
            String fullName,
            String cpf,
            LocalDate dateOfBirth,
            DocumentType documentType,
            String documentNumber
    ) {
        this(fullName, cpf, dateOfBirth, documentType, documentNumber, GuestProfile.EMPTY);
    }

    /** Mesmos dados básicos com outro perfil. */
    public GuestPersonalData withProfile(GuestProfile newProfile) {
        return new GuestPersonalData(fullName, cpf, dateOfBirth, documentType, documentNumber, newProfile);
    }
}
