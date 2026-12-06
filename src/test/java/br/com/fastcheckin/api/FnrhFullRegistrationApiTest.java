package br.com.fastcheckin.api;

import br.com.fastcheckin.domain.fnrh.FnrhDetails;
import br.com.fastcheckin.domain.fnrh.FnrhRegistrationRepository;
import br.com.fastcheckin.domain.fnrh.FnrhRegistrationService;
import br.com.fastcheckin.domain.guest.DocumentType;
import br.com.fastcheckin.domain.guest.Guest;
import br.com.fastcheckin.domain.guest.GuestPersonalData;
import br.com.fastcheckin.domain.guest.GuestProfile;
import br.com.fastcheckin.domain.guest.GuestRepository;
import br.com.fastcheckin.domain.guest.GuestService;
import br.com.fastcheckin.domain.guest.PersonalDataCipher;
import br.com.fastcheckin.domain.guest.Place;
import br.com.fastcheckin.domain.guest.Sex;
import br.com.fastcheckin.domain.hotel.HotelRepository;
import br.com.fastcheckin.domain.hotel.HotelService;
import br.com.fastcheckin.domain.pms.PmsPayload;
import br.com.fastcheckin.domain.stay.StayRepository;
import br.com.fastcheckin.domain.stay.StayService;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.time.LocalDate;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.endsWith;
import static org.hamcrest.Matchers.startsWith;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** Ficha FNRH completa (perfil do hóspede, apartamento e ficha para impressão). Só dados sintéticos, sem acentos nos textos de teste. */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@WithMockUser(username = "recepcao", roles = "ADMIN")
class FnrhFullRegistrationApiTest {

    private static final String PROFILE = """
            {"sex":"F","nationality":"Brasileira","email":"maria.teste@example.com",
             "phone":"(11) 90000-1234","documentIssuer":"SSP/SP","postalCode":"13000-000",
             "origin":{"country":"Brasil","state":"rj","city":"Rio de Janeiro"},
             "destination":{"country":"Brasil","state":"PE","city":"Recife"}}""";

    private static final String DETAILS = """
            {"unitNumber":"101"}""";

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private HotelService hotelService;

    @Autowired
    private StayService stayService;

    @Autowired
    private GuestService guestService;

    @Autowired
    private FnrhRegistrationService fnrhRegistrationService;

    @Autowired
    private PersonalDataCipher personalDataCipher;

    @Autowired
    private FnrhRegistrationRepository fnrhRegistrationRepository;

    @Autowired
    private StayRepository stayRepository;

    @Autowired
    private GuestRepository guestRepository;

    @Autowired
    private HotelRepository hotelRepository;

    private UUID stayId;
    private UUID guestId;

    @BeforeEach
    void createStayAndGuest() {
        UUID hotelId = hotelService.register("Hotel " + UUID.randomUUID()).getId();
        stayId = stayService.schedule(hotelId, LocalDate.of(2026, 12, 3), LocalDate.of(2026, 12, 5)).getId();
        guestId = guestService.register(new GuestPersonalData(
                "Pessoa de Teste", "12345678901", LocalDate.of(1990, 4, 12), DocumentType.CNH, "TESTE-123"
        )).getId();
    }

    @AfterEach
    void cleanUp() {
        fnrhRegistrationRepository.deleteAll();
        stayRepository.deleteAll();
        guestRepository.deleteAll();
        hotelRepository.deleteAll();
    }

    private static String idOf(String json) {
        return json.replaceAll(".*\"id\":\"([^\"]+)\".*", "$1");
    }

    private String guestBody(String profileJson) {
        return "{\"fullName\":\"Pessoa de Teste\",\"cpf\":\"12345678901\",\"dateOfBirth\":\"1990-04-12\","
                + "\"documentType\":\"CNH\",\"documentNumber\":\"TESTE-123\",\"consentAccepted\":true"
                + (profileJson == null ? "" : ",\"profile\":" + profileJson) + "}";
    }

    private String createGuestWithProfile() throws Exception {
        String json = mockMvc.perform(post("/api/v1/guests")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(guestBody(PROFILE)))
                .andExpect(status().isCreated())
                .andReturn().getResponse().getContentAsString();
        return idOf(json);
    }

    private String createFnrh(String detailsJson) throws Exception {
        String body = "{\"stayId\":\"" + stayId + "\",\"guestId\":\"" + guestId + "\""
                + (detailsJson == null ? "" : ",\"details\":" + detailsJson) + "}";
        String json = mockMvc.perform(post("/api/v1/fnrh-registrations")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isCreated())
                .andReturn().getResponse().getContentAsString();
        return idOf(json);
    }

    private int auditCount(String id, String action) throws Exception {
        String json = mockMvc.perform(get("/api/v1/audit").param("guestId", id))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return json.split("\"action\":\"" + action + "\"", -1).length - 1;
    }

    // ---------------------------------------------------------------- perfil do hóspede

    @Test
    void createsGuestWithTheFullProfileAndMasksTheContactData() throws Exception {
        String json = mockMvc.perform(post("/api/v1/guests")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(guestBody(PROFILE)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.profile.sex").value("F"))
                .andExpect(jsonPath("$.profile.nationality").value("Brasileira"))
                .andExpect(jsonPath("$.profile.occupation").doesNotExist())
                .andExpect(jsonPath("$.profile.emailMasked").value("m***@example.com"))
                .andExpect(jsonPath("$.profile.phoneMasked").value(endsWith("1234")))
                .andExpect(jsonPath("$.profile.documentIssuer").value("SSP/SP"))
                .andExpect(jsonPath("$.profile.postalCodeMasked").value("*****-000"))
                .andExpect(jsonPath("$.profile.residence").doesNotExist())
                .andExpect(jsonPath("$.profile.origin.state").value("RJ"))
                .andExpect(jsonPath("$.profile.origin.city").value("Rio de Janeiro"))
                .andExpect(jsonPath("$.profile.destination.city").value("Recife"))
                .andReturn().getResponse().getContentAsString();

        assertThat(json)
                .doesNotContain("maria.teste@example.com")
                .doesNotContain("90000")
                .doesNotContain("13000")
                .doesNotContain("12345678901");
    }

    @Test
    void storesTheProfileOnlyInsideTheCiphertext() throws Exception {
        String id = createGuestWithProfile();

        String stored = guestRepository.findById(UUID.fromString(id)).orElseThrow().getPersonalDataCiphertext();
        assertThat(stored)
                .startsWith("v1:")
                .doesNotContain("maria.teste")
                .doesNotContain("Recife")
                .doesNotContain("13000000");
    }

    @Test
    void returnsTheFullProfileToTheReceptionWithoutCacheAndAuditsTheRead() throws Exception {
        String id = createGuestWithProfile();
        int readsBefore = auditCount(id, "READ");

        mockMvc.perform(get("/api/v1/guests/" + id + "/profile"))
                .andExpect(status().isOk())
                .andExpect(header().string("Cache-Control", containsString("no-store")))
                .andExpect(jsonPath("$.email").value("maria.teste@example.com"))
                .andExpect(jsonPath("$.phone").value("(11) 90000-1234"))
                .andExpect(jsonPath("$.postalCode").value("13000000"))
                .andExpect(jsonPath("$.destination.state").value("PE"));

        assertThat(auditCount(id, "READ")).isGreaterThan(readsBefore);
    }

    @Test
    void updatingTheBasicDataWithoutProfileKeepsTheProfile() throws Exception {
        String id = createGuestWithProfile();

        mockMvc.perform(put("/api/v1/guests/" + id)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"fullName":"Pessoa Corrigida","cpf":"12345678901","dateOfBirth":"1990-04-12",
                                 "documentType":"CNH","documentNumber":"TESTE-123"}"""))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.fullName").value("Pessoa Corrigida"))
                .andExpect(jsonPath("$.profile.sex").value("F"));

        mockMvc.perform(get("/api/v1/guests/" + id + "/profile"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.email").value("maria.teste@example.com"));
    }

    @Test
    void updateProfileReplacesOnlyTheProfileAndAuditsIt() throws Exception {
        String id = createGuestWithProfile();
        int updatesBefore = auditCount(id, "UPDATE");

        mockMvc.perform(put("/api/v1/guests/" + id + "/profile")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"sex\":\"M\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.fullName").value("Pessoa de Teste"))
                .andExpect(jsonPath("$.profile.sex").value("M"))
                .andExpect(jsonPath("$.profile.emailMasked").isEmpty())
                .andExpect(jsonPath("$.profile.destination.city").isEmpty());

        mockMvc.perform(get("/api/v1/guests/" + id + "/profile"))
                .andExpect(jsonPath("$.sex").value("M"))
                .andExpect(jsonPath("$.email").isEmpty());

        assertThat(auditCount(id, "UPDATE")).isGreaterThan(updatesBefore);
    }

    @Test
    void anEmptyProfileBodyClearsTheExtraData() throws Exception {
        String id = createGuestWithProfile();

        mockMvc.perform(put("/api/v1/guests/" + id + "/profile")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.fullName").value("Pessoa de Teste"))
                .andExpect(jsonPath("$.profile.sex").isEmpty());
    }

    @Test
    void rejectsAnInvalidProfile() throws Exception {
        mockMvc.perform(post("/api/v1/guests")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(guestBody("{\"email\":\"isso-nao-e-email\",\"phone\":\"abc\"}")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.details").isArray());

        mockMvc.perform(post("/api/v1/guests")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(guestBody("{\"sex\":\"X\"}")))
                .andExpect(status().isBadRequest());

        mockMvc.perform(post("/api/v1/guests")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(guestBody("{\"origin\":{\"city\":\"" + "x".repeat(81) + "\"}}")))
                .andExpect(status().isBadRequest());

        for (String cep : new String[]{"1300-000", "130000000", "abcde-fgh"}) {
            mockMvc.perform(post("/api/v1/guests")
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(guestBody("{\"postalCode\":\"" + cep + "\"}")))
                    .andExpect(status().isBadRequest());
        }
    }

    @Test
    void acceptsSexOtherAndAPostalCodeWithOrWithoutTheDash() throws Exception {
        for (String cep : new String[]{"13000-000", "13000000", ""}) {
            mockMvc.perform(post("/api/v1/guests")
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(guestBody("{\"sex\":\"O\",\"postalCode\":\"" + cep + "\"}")))
                    .andExpect(status().isCreated())
                    .andExpect(jsonPath("$.profile.sex").value("O"));
        }
    }

    @Test
    void readsAGuestSavedBeforeTheFullFicha() throws Exception {
        // dados cifrados como o sistema gravava antes: JSON sem o campo "profile"
        String oldJson = "{\"fullName\":\"Pessoa Antiga\",\"cpf\":\"12345678901\",\"dateOfBirth\":\"1990-04-12\","
                + "\"documentType\":\"RG\",\"documentNumber\":\"RG-1\"}";
        Guest old = guestRepository.save(new Guest(personalDataCipher.encrypt(oldJson)));

        mockMvc.perform(get("/api/v1/guests/" + old.getId()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.fullName").value("Pessoa Antiga"))
                .andExpect(jsonPath("$.profile.sex").isEmpty())
                .andExpect(jsonPath("$.profile.emailMasked").isEmpty());

        mockMvc.perform(get("/api/v1/guests/" + old.getId() + "/profile"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.sex").isEmpty())
                .andExpect(jsonPath("$.postalCode").isEmpty());
    }

    @Test
    void readsAProfileSavedByThePreviousVersionIgnoringOccupationAndResidence() throws Exception {
        // a versão anterior da ficha guardava profissão e residência por cidade
        String oldJson = "{\"fullName\":\"Pessoa Antiga\",\"cpf\":\"12345678901\",\"dateOfBirth\":\"1990-04-12\","
                + "\"documentType\":\"RG\",\"documentNumber\":\"RG-1\",\"profile\":{\"sex\":\"F\","
                + "\"occupation\":\"Professora\",\"residence\":{\"country\":\"Brasil\",\"state\":\"SP\",\"city\":\"Campinas\"},"
                + "\"origin\":{\"country\":\"Brasil\",\"state\":\"RJ\",\"city\":\"Niteroi\"}}}";
        Guest old = guestRepository.save(new Guest(personalDataCipher.encrypt(oldJson)));

        mockMvc.perform(get("/api/v1/guests/" + old.getId() + "/profile"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.sex").value("F"))
                .andExpect(jsonPath("$.origin.city").value("Niteroi"))
                .andExpect(jsonPath("$.postalCode").isEmpty());
    }

    // ---------------------------------------------------------------- dados da hospedagem

    @Test
    void createsTheFnrhWithTheApartment() throws Exception {
        mockMvc.perform(post("/api/v1/fnrh-registrations")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"stayId\":\"" + stayId + "\",\"guestId\":\"" + guestId + "\",\"details\":" + DETAILS + "}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.status").value("PENDING"))
                .andExpect(jsonPath("$.unitNumber").value("101"))
                .andExpect(jsonPath("$.travelReason").doesNotExist())
                .andExpect(jsonPath("$.guestsCount").doesNotExist());

        mockMvc.perform(get("/api/v1/fnrh-registrations"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].unitNumber").value("101"));
    }

    @Test
    void aFnrhWithoutDetailsStillWorksAndHasNoApartment() throws Exception {
        mockMvc.perform(post("/api/v1/fnrh-registrations")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"stayId\":\"" + stayId + "\",\"guestId\":\"" + guestId + "\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.unitNumber").isEmpty());
    }

    @Test
    void updatesTheApartmentLaterAndAuditsIt() throws Exception {
        String id = createFnrh(null);
        int updatesBefore = auditCount(id, "UPDATE"); // a auditoria da FNRH usa o id da própria FNRH

        mockMvc.perform(put("/api/v1/fnrh-registrations/" + id + "/details")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"unitNumber\":\" 205 \"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.unitNumber").value("205"));

        mockMvc.perform(get("/api/v1/fnrh-registrations/" + id))
                .andExpect(jsonPath("$.unitNumber").value("205"));

        // um corpo vazio limpa o apartamento
        mockMvc.perform(put("/api/v1/fnrh-registrations/" + id + "/details")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.unitNumber").isEmpty());

        assertThat(auditCount(id, "UPDATE")).isGreaterThan(updatesBefore);
    }

    @Test
    void rejectsAnApartmentLongerThanTwentyCharacters() throws Exception {
        String id = createFnrh(null);

        mockMvc.perform(put("/api/v1/fnrh-registrations/" + id + "/details")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"unitNumber\":\"123456789012345678901\"}"))
                .andExpect(status().isBadRequest());
        // e não aceita criar com valor fora da regra
        mockMvc.perform(post("/api/v1/fnrh-registrations")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"stayId\":\"" + stayId + "\",\"guestId\":\"" + guestId + "\",\"details\":{\"unitNumber\":\"123456789012345678901\"}}"))
                .andExpect(status().isBadRequest());
    }

    @Test
    void returnsNotFoundWhenCompletingAnUnknownFnrh() throws Exception {
        mockMvc.perform(put("/api/v1/fnrh-registrations/" + UUID.randomUUID() + "/details")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(DETAILS))
                .andExpect(status().isNotFound());
    }

    @Test
    void refusesToChangeTheDetailsAfterTheFnrhWasSentToThePms() throws Exception {
        String id = createFnrh(DETAILS);
        fnrhRegistrationService.recordPmsSent(UUID.fromString(id), 1);

        mockMvc.perform(put("/api/v1/fnrh-registrations/" + id + "/details")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"unitNumber\":\"500\"}"))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.details[0]").value("codigo: FNRH_JA_ENVIADA"));

        mockMvc.perform(get("/api/v1/fnrh-registrations/" + id))
                .andExpect(jsonPath("$.unitNumber").value("101"));
    }

    // ---------------------------------------------------------------- envio ao PMS

    @Test
    void thePmsPayloadCarriesTheProfileAndTheDetails() {
        guestService.updateProfile(guestId, new GuestProfile(
                Sex.F, "Brasileira", "maria.teste@example.com", "(11) 90000-1234", "SSP/SP", "13000-000",
                new Place("Brasil", "RJ", "Rio de Janeiro"), new Place("Brasil", "PE", "Recife")));
        UUID fnrhId = fnrhRegistrationService.register(stayId, guestId, new FnrhDetails("101")).getId();

        PmsPayload payload = fnrhRegistrationService.pmsPayload(fnrhId);

        assertThat(payload.fullName()).isEqualTo("Pessoa de Teste");
        assertThat(payload.profile().sex()).isEqualTo(Sex.F);
        assertThat(payload.profile().email()).isEqualTo("maria.teste@example.com");
        assertThat(payload.profile().destination().city()).isEqualTo("Recife");
        assertThat(payload.profile().postalCode()).isEqualTo("13000000");
        assertThat(payload.details().unitNumber()).isEqualTo("101");
    }

    // ---------------------------------------------------------------- ficha para impressão

    private UUID createCompleteFnrh() {
        guestService.updateProfile(guestId, new GuestProfile(
                Sex.O, "Brasileira", "maria.teste@example.com", "(11) 90000-1234", "SSP/SP", "13000-000",
                new Place("Brasil", "RJ", "Rio de Janeiro"), new Place("Brasil", "PE", "Recife")));
        return fnrhRegistrationService.register(stayId, guestId, new FnrhDetails("101")).getId();
    }

    @Test
    void returnsTheFullFichaForPrintingWithoutMasksAndAuditsTheRead() throws Exception {
        UUID fnrhId = createCompleteFnrh();
        int readsBefore = auditCount(fnrhId.toString(), "READ");

        mockMvc.perform(get("/api/v1/fnrh-registrations/" + fnrhId + "/ficha"))
                .andExpect(status().isOk())
                .andExpect(header().string("Cache-Control", containsString("no-store")))
                .andExpect(jsonPath("$.id").value(fnrhId.toString()))
                .andExpect(jsonPath("$.status").value("PENDING"))
                .andExpect(jsonPath("$.pmsStatus").value("NOT_SENT"))
                .andExpect(jsonPath("$.hotelName").value(startsWith("Hotel ")))
                .andExpect(jsonPath("$.arrivalDate").value("2026-12-03"))
                .andExpect(jsonPath("$.departureDate").value("2026-12-05"))
                .andExpect(jsonPath("$.unitNumber").value("101"))
                // dados do hóspede inteiros, sem máscara: é a ficha que o hotel guarda
                .andExpect(jsonPath("$.fullName").value("Pessoa de Teste"))
                .andExpect(jsonPath("$.cpf").value("12345678901"))
                .andExpect(jsonPath("$.dateOfBirth").value("1990-04-12"))
                .andExpect(jsonPath("$.documentType").value("CNH"))
                .andExpect(jsonPath("$.documentNumber").value("TESTE-123"))
                .andExpect(jsonPath("$.profile.sex").value("O"))
                .andExpect(jsonPath("$.profile.email").value("maria.teste@example.com"))
                .andExpect(jsonPath("$.profile.phone").value("(11) 90000-1234"))
                .andExpect(jsonPath("$.profile.postalCode").value("13000000"))
                .andExpect(jsonPath("$.profile.origin.city").value("Rio de Janeiro"))
                .andExpect(jsonPath("$.profile.destination.city").value("Recife"));

        assertThat(auditCount(fnrhId.toString(), "READ")).isGreaterThan(readsBefore);
        // a leitura dos dados pessoais também fica na auditoria do hóspede
        assertThat(auditCount(guestId.toString(), "READ")).isPositive();
    }

    @Test
    void theFichaOfACheckinMadeBeforeTheCompletionComesWithEmptyExtras() throws Exception {
        UUID fnrhId = fnrhRegistrationService.register(stayId, guestId).getId();

        mockMvc.perform(get("/api/v1/fnrh-registrations/" + fnrhId + "/ficha"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.fullName").value("Pessoa de Teste"))
                .andExpect(jsonPath("$.cpf").value("12345678901"))
                .andExpect(jsonPath("$.unitNumber").isEmpty())
                .andExpect(jsonPath("$.profile.sex").isEmpty())
                .andExpect(jsonPath("$.profile.postalCode").isEmpty());
    }

    @Test
    void returnsNotFoundForTheFichaOfAnUnknownFnrh() throws Exception {
        mockMvc.perform(get("/api/v1/fnrh-registrations/" + UUID.randomUUID() + "/ficha"))
                .andExpect(status().isNotFound());
    }

    // ---------------------------------------------------------------- perfis de acesso

    @Test
    @WithMockUser(username = "totem", roles = "TOTEM")
    void theTotemCannotReadOrEditTheFullProfileTheDetailsOrTheFicha() throws Exception {
        UUID fnrhId = fnrhRegistrationService.register(stayId, guestId).getId();

        mockMvc.perform(get("/api/v1/guests/" + guestId + "/profile"))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/v1/fnrh-registrations/" + fnrhId + "/ficha"))
                .andExpect(status().isForbidden());
        mockMvc.perform(put("/api/v1/guests/" + guestId + "/profile")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"sex\":\"M\"}"))
                .andExpect(status().isForbidden());
        mockMvc.perform(put("/api/v1/fnrh-registrations/" + fnrhId + "/details")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(DETAILS))
                .andExpect(status().isForbidden());
    }

    @Test
    @WithMockUser(username = "balcao", roles = "RECEPCIONISTA")
    void theReceptionistCanCompleteTheFicha() throws Exception {
        UUID fnrhId = fnrhRegistrationService.register(stayId, guestId).getId();

        mockMvc.perform(put("/api/v1/guests/" + guestId + "/profile")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(PROFILE))
                .andExpect(status().isOk());
        mockMvc.perform(put("/api/v1/fnrh-registrations/" + fnrhId + "/details")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(DETAILS))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.unitNumber").value("101"));
        mockMvc.perform(get("/api/v1/fnrh-registrations/" + fnrhId + "/ficha"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.profile.sex").value("F"))
                .andExpect(jsonPath("$.cpf").value("12345678901"));
    }
}
