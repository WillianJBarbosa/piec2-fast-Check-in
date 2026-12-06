package br.com.fastcheckin.domain.guest;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

/**
 * Dados do hóspede que a FNRH oficial pede além de nome, CPF, nascimento e
 * documento. Tudo é opcional para não quebrar o check-in do totem: quem
 * preenche é a recepção. Segue cifrado junto com os demais dados pessoais
 * (dentro do mesmo JSON cifrado do hóspede), nunca em colunas abertas.
 *
 * <p>Mapa para a FNRH oficial: sexo (snsexo), nacionalidade, órgão expedidor do
 * documento, procedência e destino. A residência é só o CEP (oito dígitos, guardados
 * sem o traço). E-mail e telefone são campos opcionais da ficha.
 *
 * <p>{@code ignoreUnknown}: perfis gravados numa versão anterior (com profissão e
 * residência por cidade) continuam legíveis; esses campos são simplesmente ignorados.
 */
@JsonIgnoreProperties(ignoreUnknown = true)
public record GuestProfile(
        Sex sex,
        String nationality,
        String email,
        String phone,
        String documentIssuer,
        String postalCode,
        Place origin,
        Place destination
) {

    public static final GuestProfile EMPTY =
            new GuestProfile(null, null, null, null, null, null, null, null);

    public GuestProfile {
        nationality = Place.clean(nationality);
        email = Place.clean(email);
        phone = Place.clean(phone);
        documentIssuer = Place.clean(documentIssuer);
        postalCode = cleanPostalCode(postalCode);
        origin = origin == null ? Place.EMPTY : origin;
        destination = destination == null ? Place.EMPTY : destination;
    }

    /** Verdadeiro quando algum campo do perfil foi preenchido. */
    public boolean hasAnyData() {
        return sex != null
                || nationality != null
                || email != null
                || phone != null
                || documentIssuer != null
                || postalCode != null
                || origin.hasAnyData()
                || destination.hasAnyData();
    }

    /** Só os 8 dígitos do CEP (aceita "13000-000" e "13000000"); vazio vira nulo; outra coisa é erro. */
    static String cleanPostalCode(String value) {
        if (value == null || value.isBlank()) {
            return null;
        }
        String digits = value.replaceAll("\\D", "");
        if (digits.length() != 8) {
            throw new IllegalArgumentException("O CEP deve ter 8 dígitos.");
        }
        return digits;
    }
}
