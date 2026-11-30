package br.com.fastcheckin.api;

import br.com.fastcheckin.domain.consent.ConsentPurpose;
import br.com.fastcheckin.domain.fnrh.FnrhRegistrationRepository;
import br.com.fastcheckin.domain.fnrh.FnrhRegistrationService;
import br.com.fastcheckin.domain.guest.DocumentType;
import br.com.fastcheckin.domain.guest.GuestPersonalData;
import br.com.fastcheckin.domain.guest.GuestRepository;
import br.com.fastcheckin.domain.guest.GuestService;
import br.com.fastcheckin.domain.hotel.HotelRepository;
import br.com.fastcheckin.domain.hotel.HotelService;
import br.com.fastcheckin.domain.pms.PmsClient;
import br.com.fastcheckin.domain.pms.PmsException;
import br.com.fastcheckin.domain.pms.PmsPayload;
import br.com.fastcheckin.domain.pms.PmsReceipt;
import br.com.fastcheckin.domain.stay.StayRepository;
import br.com.fastcheckin.domain.stay.StayService;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.test.context.support.WithAnonymousUser;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.hasItem;
import static org.hamcrest.Matchers.not;
import static org.hamcrest.Matchers.containsString;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doReturn;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.reset;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Envio da FNRH confirmada ao PMS (M20) com o PMS simulado por um dublê. Só
 * dados sintéticos. Sem espera entre as tentativas e com 3 tentativas no máximo.
 */
@SpringBootTest(properties = {"app.pms.max-attempts=3", "app.pms.retry-delay-millis=0"})
@AutoConfigureMockMvc
@ActiveProfiles("test")
@WithMockUser(roles = "RECEPCIONISTA")
class PmsApiTest {

    private static final String NAME = "PESSOA DE TESTE";
    private static final String CPF = "11144477735";
    private static final PmsReceipt RECEIPT = new PmsReceipt("PMS-000001", false);

    @Autowired
    private MockMvc mockMvc;

    @MockitoBean
    private PmsClient pmsClient;

    @Autowired
    private HotelService hotelService;

    @Autowired
    private StayService stayService;

    @Autowired
    private GuestService guestService;

    @Autowired
    private br.com.fastcheckin.domain.consent.ConsentService consentService;

    @Autowired
    private FnrhRegistrationService fnrhRegistrationService;

    @Autowired
    private FnrhRegistrationRepository fnrhRegistrationRepository;

    @Autowired
    private StayRepository stayRepository;

    @Autowired
    private GuestRepository guestRepository;

    @Autowired
    private HotelRepository hotelRepository;

    private UUID hotelId;
    private UUID stayId;
    private UUID fnrhId;

    @BeforeEach
    void createConfirmedFnrh() {
        hotelId = hotelService.register("Hotel " + UUID.randomUUID()).getId();
        stayId = stayService.schedule(hotelId, LocalDate.of(2026, 12, 3), LocalDate.of(2026, 12, 5)).getId();
        UUID guestId = guestService.register(new GuestPersonalData(
                NAME, CPF, LocalDate.of(1985, 9, 3), DocumentType.CNH, "TESTE-123")).getId();
        consentService.grant(guestId, ConsentPurpose.CHECKIN_FNRH);
        fnrhId = fnrhRegistrationService.register(stayId, guestId).getId();
        fnrhRegistrationService.confirm(fnrhId);
    }

    @AfterEach
    void cleanUp() {
        fnrhRegistrationRepository.deleteAll();
        stayRepository.deleteAll();
        guestRepository.deleteAll();
        hotelRepository.deleteAll();
    }

    private ResultActions send(UUID id) throws Exception {
        return mockMvc.perform(post("/api/v1/fnrh-registrations/" + id + "/send-to-pms"));
    }

    private static PmsException unavailable() {
        return new PmsException(503, "PMS_INDISPONIVEL", "O PMS não está disponível no momento.", true);
    }

    @Test
    void aFnrhIsNotSentUntilSomeoneSendsIt() throws Exception {
        mockMvc.perform(get("/api/v1/fnrh-registrations/" + fnrhId))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.pmsStatus").value("NOT_SENT"))
                .andExpect(jsonPath("$.pmsAttempts").value(0));
        verifyNoInteractions(pmsClient);
    }

    @Test
    void sendsTheConfirmedFnrhOnceWithAStableIdempotencyKey() throws Exception {
        doReturn(RECEIPT).when(pmsClient).send(any(), any());

        send(fnrhId)
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.pmsStatus").value("SENT"))
                .andExpect(jsonPath("$.pmsAttempts").value(1))
                .andExpect(jsonPath("$.pmsSentAt").isNotEmpty());

        ArgumentCaptor<PmsPayload> payload = ArgumentCaptor.forClass(PmsPayload.class);
        verify(pmsClient).send(payload.capture(), eq("fnrh-" + fnrhId));
        assertThat(payload.getValue().fnrhId()).isEqualTo(fnrhId);
        assertThat(payload.getValue().stayId()).isEqualTo(stayId);
        assertThat(payload.getValue().hotelId()).isEqualTo(hotelId);
        assertThat(payload.getValue().arrivalDate()).isEqualTo(LocalDate.of(2026, 12, 3));
        assertThat(payload.getValue().fullName()).isEqualTo(NAME);
        assertThat(payload.getValue().documentType()).isEqualTo("CNH");
    }

    @Test
    void sendingAgainDoesNotCallThePmsAgain() throws Exception {
        doReturn(RECEIPT).when(pmsClient).send(any(), any());

        send(fnrhId).andExpect(status().isOk());
        send(fnrhId)
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.pmsStatus").value("SENT"))
                .andExpect(jsonPath("$.pmsAttempts").value(1));

        verify(pmsClient, times(1)).send(any(), any());
    }

    @Test
    void aFnrhThatIsNotConfirmedIsNotSent() throws Exception {
        UUID guestId = guestService.register(new GuestPersonalData(
                "OUTRA PESSOA", "52998224725", LocalDate.of(1990, 1, 2), DocumentType.RG, "RG-999")).getId();
        consentService.grant(guestId, ConsentPurpose.CHECKIN_FNRH);
        UUID pendingId = fnrhRegistrationService.register(stayId, guestId).getId();

        send(pendingId)
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.details", hasItem("codigo: FNRH_NAO_CONFIRMADA")));

        verifyNoInteractions(pmsClient);
    }

    @Test
    void retriesATransientFailureAndThenSucceeds() throws Exception {
        doThrow(unavailable()).doThrow(unavailable()).doReturn(RECEIPT).when(pmsClient).send(any(), any());

        send(fnrhId)
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.pmsStatus").value("SENT"))
                .andExpect(jsonPath("$.pmsAttempts").value(3));

        ArgumentCaptor<String> keys = ArgumentCaptor.forClass(String.class);
        verify(pmsClient, times(3)).send(any(), keys.capture());
        assertThat(keys.getAllValues()).containsOnly("fnrh-" + fnrhId);
    }

    @Test
    void marksSendErrorWhenAllAttemptsFailAndAllowsResendingLater() throws Exception {
        doThrow(unavailable()).when(pmsClient).send(any(), any());

        send(fnrhId)
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.details", hasItem("codigo: PMS_INDISPONIVEL")));
        verify(pmsClient, times(3)).send(any(), any());

        mockMvc.perform(get("/api/v1/fnrh-registrations/" + fnrhId))
                .andExpect(jsonPath("$.status").value("CONFIRMED"))
                .andExpect(jsonPath("$.pmsStatus").value("SEND_ERROR"))
                .andExpect(jsonPath("$.pmsAttempts").value(3))
                .andExpect(jsonPath("$.pmsSentAt").doesNotExist());

        reset(pmsClient);
        doReturn(RECEIPT).when(pmsClient).send(any(), any());
        send(fnrhId)
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.pmsStatus").value("SENT"))
                .andExpect(jsonPath("$.pmsAttempts").value(4));
    }

    @Test
    void aRefusalIsNotRetried() throws Exception {
        doThrow(new PmsException(502, "PMS_RECUSOU", "O PMS recusou o envio.", false))
                .when(pmsClient).send(any(), any());

        send(fnrhId)
                .andExpect(status().isBadGateway())
                .andExpect(jsonPath("$.details", hasItem("codigo: PMS_RECUSOU")));

        verify(pmsClient, times(1)).send(any(), any());
        mockMvc.perform(get("/api/v1/fnrh-registrations/" + fnrhId))
                .andExpect(jsonPath("$.pmsStatus").value("SEND_ERROR"))
                .andExpect(jsonPath("$.pmsAttempts").value(1));
    }

    @Test
    void errorResponsesNeverCarryPersonalData() throws Exception {
        doThrow(unavailable()).when(pmsClient).send(any(), any());

        send(fnrhId)
                .andExpect(content().string(not(containsString(NAME))))
                .andExpect(content().string(not(containsString(CPF))));
    }

    @Test
    void unknownFnrhIsNotFound() throws Exception {
        send(UUID.randomUUID()).andExpect(status().isNotFound());
        verifyNoInteractions(pmsClient);
    }

    @Test
    @WithMockUser(roles = "TOTEM")
    void theTotemProfileCannotSendToThePms() throws Exception {
        send(fnrhId).andExpect(status().isForbidden());
        verifyNoInteractions(pmsClient);
    }

    @Test
    @WithAnonymousUser
    void anonymousCallsAreRejected() throws Exception {
        send(fnrhId).andExpect(status().isUnauthorized());
        verifyNoInteractions(pmsClient);
    }
}
