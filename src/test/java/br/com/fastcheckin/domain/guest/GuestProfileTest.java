package br.com.fastcheckin.domain.guest;

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import com.fasterxml.jackson.databind.json.JsonMapper;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import org.junit.jupiter.api.Test;

import java.time.LocalDate;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrows;

/** Perfil da FNRH completa e a leitura de hóspedes gravados antes dele. Só dados sintéticos. */
class GuestProfileTest {

    /** Mesma configuração que o Spring Boot dá ao ObjectMapper da API. */
    private final ObjectMapper objectMapper = JsonMapper.builder()
            .addModule(new JavaTimeModule())
            .configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false)
            .configure(SerializationFeature.WRITE_DATES_AS_TIMESTAMPS, false)
            .build();

    private static GuestProfile fullProfile() {
        return new GuestProfile(
                Sex.F, "Brasileira", "maria@example.com", "(11) 90000-1234", "SSP/SP", "13000-000",
                new Place("Brasil", "RJ", "Rio de Janeiro"),
                new Place("Brasil", null, "Recife"));
    }

    @Test
    void blankTextBecomesNullAndStateIsUpperCase() {
        GuestProfile profile = new GuestProfile(
                null, "  Brasileira ", "", " 11 90000-0000 ", null, "   ",
                new Place(" Brasil ", "sp", " "), null);

        assertThat(profile.nationality()).isEqualTo("Brasileira");
        assertThat(profile.email()).isNull();
        assertThat(profile.phone()).isEqualTo("11 90000-0000");
        assertThat(profile.postalCode()).isNull();
        assertThat(profile.origin().country()).isEqualTo("Brasil");
        assertThat(profile.origin().state()).isEqualTo("SP");
        assertThat(profile.origin().city()).isNull();
        // lugar ausente vira "vazio", nunca nulo
        assertThat(profile.destination().hasAnyData()).isFalse();
    }

    @Test
    void postalCodeKeepsOnlyTheEightDigits() {
        assertThat(profileWithCep("13000-000").postalCode()).isEqualTo("13000000");
        assertThat(profileWithCep(" 13000000 ").postalCode()).isEqualTo("13000000");
        assertThat(profileWithCep("13.000-000").postalCode()).isEqualTo("13000000");
        assertThat(profileWithCep("").postalCode()).isNull();
        assertThat(profileWithCep(null).postalCode()).isNull();
    }

    @Test
    void rejectsAPostalCodeThatIsNotEightDigits() {
        assertThrows(IllegalArgumentException.class, () -> profileWithCep("1300-000"));
        assertThrows(IllegalArgumentException.class, () -> profileWithCep("130000000"));
        assertThrows(IllegalArgumentException.class, () -> profileWithCep("abcde-fgh"));
    }

    @Test
    void sexAcceptsMasculineFeminineAndOther() {
        assertThat(Sex.values()).containsExactly(Sex.M, Sex.F, Sex.O);
    }

    @Test
    void emptyProfileHasNoDataAndAnyFieldMakesItNonEmpty() {
        assertThat(GuestProfile.EMPTY.hasAnyData()).isFalse();
        assertThat(new GuestProfile(Sex.O, null, null, null, null, null, null, null).hasAnyData()).isTrue();
        assertThat(profileWithCep("13000-000").hasAnyData()).isTrue();
        assertThat(new GuestProfile(null, null, null, null, null, null, null,
                new Place(null, null, "Recife")).hasAnyData()).isTrue();
    }

    @Test
    void readsAProfileSavedByThePreviousVersionIgnoringOccupationAndResidence() throws Exception {
        // a versão anterior da ficha guardava profissão e residência por cidade: continuam legíveis, só são ignorados
        String old = "{\"fullName\":\"Pessoa Antiga\",\"cpf\":\"12345678901\",\"dateOfBirth\":\"1990-04-12\","
                + "\"documentType\":\"RG\",\"documentNumber\":\"RG-1\",\"profile\":{\"sex\":\"F\","
                + "\"occupation\":\"Professora\",\"residence\":{\"country\":\"Brasil\",\"state\":\"SP\",\"city\":\"Campinas\"},"
                + "\"origin\":{\"country\":\"Brasil\",\"state\":\"RJ\",\"city\":\"Niteroi\"}}}";

        GuestProfile profile = objectMapper.readValue(old, GuestPersonalData.class).profile();

        assertThat(profile.sex()).isEqualTo(Sex.F);
        assertThat(profile.origin().city()).isEqualTo("Niteroi");
        assertThat(profile.postalCode()).isNull();
    }

    private static GuestProfile profileWithCep(String cep) {
        return new GuestProfile(null, null, null, null, null, cep, null, null);
    }

    @Test
    void readsPersonalDataSavedBeforeTheFullFicha() throws Exception {
        // JSON que o sistema gravava (cifrado) antes do perfil existir: sem o campo "profile"
        String old = "{\"fullName\":\"Pessoa Antiga\",\"cpf\":\"12345678901\",\"dateOfBirth\":\"1990-04-12\","
                + "\"documentType\":\"RG\",\"documentNumber\":\"RG-1\"}";

        GuestPersonalData data = objectMapper.readValue(old, GuestPersonalData.class);

        assertThat(data.fullName()).isEqualTo("Pessoa Antiga");
        assertThat(data.profile()).isNotNull();
        assertThat(data.profile().hasAnyData()).isFalse();
    }

    @Test
    void treatsAnExplicitNullProfileAsEmpty() throws Exception {
        String json = "{\"fullName\":\"Pessoa de Teste\",\"cpf\":\"12345678901\",\"dateOfBirth\":\"1990-04-12\","
                + "\"documentType\":\"CNH\",\"documentNumber\":\"TESTE-123\",\"profile\":null}";

        assertThat(objectMapper.readValue(json, GuestPersonalData.class).profile().hasAnyData()).isFalse();
    }

    @Test
    void writesAndReadsTheFullProfile() throws Exception {
        GuestPersonalData original = new GuestPersonalData(
                "Maria Teste", "11144477735", LocalDate.of(1985, 9, 3), DocumentType.CNH, "TESTE-123", fullProfile());

        String json = objectMapper.writeValueAsString(original);
        GuestPersonalData back = objectMapper.readValue(json, GuestPersonalData.class);

        assertThat(back).isEqualTo(original);
        assertThat(json).contains("\"dateOfBirth\":\"1985-09-03\"");
        assertThat(json).doesNotContain("hasAnyData");
    }

    @Test
    void basicConstructorLeavesTheProfileEmpty() {
        GuestPersonalData basic = new GuestPersonalData(
                "Pessoa de Teste", "12345678901", LocalDate.of(1990, 4, 12), DocumentType.RG, "RG-1");

        assertThat(basic.profile()).isEqualTo(GuestProfile.EMPTY);
    }

    @Test
    void withProfileReplacesOnlyTheProfile() {
        GuestPersonalData basic = new GuestPersonalData(
                "Pessoa de Teste", "12345678901", LocalDate.of(1990, 4, 12), DocumentType.RG, "RG-1");

        GuestPersonalData withProfile = basic.withProfile(fullProfile());

        assertThat(withProfile.fullName()).isEqualTo("Pessoa de Teste");
        assertThat(withProfile.cpf()).isEqualTo("12345678901");
        assertThat(withProfile.profile().email()).isEqualTo("maria@example.com");
        assertThat(withProfile.withProfile(null).profile()).isEqualTo(GuestProfile.EMPTY);
    }
}
