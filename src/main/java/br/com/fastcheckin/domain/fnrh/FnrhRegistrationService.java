package br.com.fastcheckin.domain.fnrh;

import br.com.fastcheckin.common.ResourceNotFoundException;
import br.com.fastcheckin.domain.audit.AuditAction;
import br.com.fastcheckin.domain.audit.AuditService;
import br.com.fastcheckin.domain.consent.ConsentPurpose;
import br.com.fastcheckin.domain.consent.ConsentService;
import br.com.fastcheckin.domain.facial.FacialException;
import br.com.fastcheckin.domain.facial.FacialResult;
import br.com.fastcheckin.domain.guest.Guest;
import br.com.fastcheckin.domain.guest.GuestPersonalData;
import br.com.fastcheckin.domain.guest.GuestRepository;
import br.com.fastcheckin.domain.guest.GuestService;
import br.com.fastcheckin.domain.pms.PmsException;
import br.com.fastcheckin.domain.pms.PmsPayload;
import br.com.fastcheckin.domain.pms.PmsStatus;
import br.com.fastcheckin.domain.stay.Stay;
import br.com.fastcheckin.domain.stay.StayRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

@Service
public class FnrhRegistrationService {

    private final FnrhRegistrationRepository fnrhRegistrationRepository;
    private final StayRepository stayRepository;
    private final GuestRepository guestRepository;
    private final ConsentService consentService;
    private final GuestService guestService;
    private final AuditService auditService;

    public FnrhRegistrationService(
            FnrhRegistrationRepository fnrhRegistrationRepository,
            StayRepository stayRepository,
            GuestRepository guestRepository,
            ConsentService consentService,
            GuestService guestService,
            AuditService auditService
    ) {
        this.fnrhRegistrationRepository = fnrhRegistrationRepository;
        this.stayRepository = stayRepository;
        this.guestRepository = guestRepository;
        this.consentService = consentService;
        this.guestService = guestService;
        this.auditService = auditService;
    }

    @Transactional
    public FnrhRegistration register(UUID stayId, UUID guestId) {
        return register(stayId, guestId, FnrhDetails.EMPTY);
    }

    /** Cria a FNRH já com o apartamento (UH), se vier. */
    @Transactional
    public FnrhRegistration register(UUID stayId, UUID guestId, FnrhDetails details) {
        Stay stay = stayRepository.findById(stayId)
                .orElseThrow(() -> new ResourceNotFoundException("Estadia não encontrada."));
        Guest guest = guestRepository.findById(guestId)
                .orElseThrow(() -> new ResourceNotFoundException("Hóspede não encontrado."));
        consentService.requireActive(guestId, ConsentPurpose.CHECKIN_FNRH);
        return fnrhRegistrationRepository.saveAndFlush(new FnrhRegistration(stay, guest, false, details));
    }

    /**
     * Completa ou corrige o apartamento. Depois do envio ao PMS a ficha não muda
     * mais (409), para o que o hotel recebeu continuar igual ao que está aqui.
     */
    @Transactional
    public FnrhRegistration updateDetails(UUID id, FnrhDetails details) {
        FnrhRegistration registration = get(id);
        if (registration.getPmsStatus() == PmsStatus.SENT) {
            throw new PmsException(409, "FNRH_JA_ENVIADA",
                    "Esta FNRH já foi enviada ao PMS e não pode mais ser alterada.", false);
        }
        registration.updateDetails(details);
        fnrhRegistrationRepository.flush();
        auditService.record(AuditAction.UPDATE, AuditService.FNRH, id);
        return registration;
    }

    /**
     * Cadastra o hóspede lido do documento (com o consentimento de CHECKIN_FNRH)
     * e cria a FNRH pendente na mesma transação: ou grava tudo, ou nada. A
     * leitura do OCR acontece antes, fora de transação.
     */
    @Transactional
    public FnrhRegistration registerFromDocument(UUID stayId, GuestPersonalData personalData, boolean reviewRequired) {
        Stay stay = stayRepository.findById(stayId)
                .orElseThrow(() -> new ResourceNotFoundException("Estadia não encontrada."));
        Guest guest = guestService.register(personalData);
        FnrhRegistration registration = fnrhRegistrationRepository.saveAndFlush(
                new FnrhRegistration(stay, guest, reviewRequired));
        auditService.record(AuditAction.CREATE, AuditService.FNRH, registration.getId());
        return registration;
    }

    /** Confirmação feita pelo recepcionista depois de conferir os dados; limpa a marca de revisão. */
    @Transactional
    public FnrhRegistration confirm(UUID id) {
        FnrhRegistration registration = updateStatus(id, FnrhStatus.CONFIRMED);
        auditService.record(AuditAction.UPDATE, AuditService.FNRH, id);
        return registration;
    }

    /** Grava o resultado da comparação facial (só o resultado, nunca as imagens) e audita. */
    @Transactional
    public FnrhRegistration recordFacialResult(UUID id, FacialResult result) {
        FnrhRegistration registration = get(id);
        registration.recordFacialCheck(result);
        fnrhRegistrationRepository.flush();
        auditService.record(AuditAction.UPDATE, AuditService.FNRH, id);
        return registration;
    }

    /**
     * O recepcionista confere o hóspede pessoalmente e segue, mesmo quando a
     * comparação deu "revisar" ou "diferente": o sistema nunca barra sozinho.
     * Exige que a comparação tenha sido feita antes.
     */
    @Transactional
    public FnrhRegistration confirmFacialManually(UUID id) {
        FnrhRegistration registration = get(id);
        if (!registration.hasFacialCheck()) {
            throw new FacialException(409, "VERIFICACAO_FACIAL_PENDENTE",
                    "A comparação facial ainda não foi feita para esta FNRH.");
        }
        registration.confirmFacialManually();
        fnrhRegistrationRepository.flush();
        auditService.record(AuditAction.UPDATE, AuditService.FNRH, id);
        return registration;
    }

    /**
     * Monta o que vai ao PMS: estadia e dados do hóspede (a leitura dos dados
     * pessoais é auditada pelo GuestService). Só existe em memória.
     */
    @Transactional(readOnly = true)
    public PmsPayload pmsPayload(UUID id) {
        FnrhRegistration registration = get(id);
        Stay stay = registration.getStay();
        GuestPersonalData data = guestService.getPersonalData(registration.getGuest().getId());
        return new PmsPayload(
                registration.getId(),
                stay.getId(),
                stay.getHotel().getId(),
                stay.getArrivalDate(),
                stay.getDepartureDate(),
                data.fullName(),
                data.cpf(),
                data.dateOfBirth(),
                data.documentType().name(),
                data.documentNumber(),
                data.profile(),
                registration.details()
        );
    }

    /**
     * Monta a ficha completa para imprimir, com os dados pessoais sem máscara. É uma leitura de
     * dados pessoais: fica na auditoria da FNRH e, pelo GuestService, na do hóspede.
     */
    @Transactional(readOnly = true)
    public FnrhFicha ficha(UUID id) {
        FnrhRegistration registration = get(id);
        Stay stay = registration.getStay();
        GuestPersonalData data = guestService.getPersonalData(registration.getGuest().getId());
        auditService.record(AuditAction.READ, AuditService.FNRH, id);
        return new FnrhFicha(
                registration.getId(),
                registration.getStatus(),
                registration.getPmsStatus(),
                registration.getCreatedAt(),
                stay.getHotel().getName(),
                stay.getArrivalDate(),
                stay.getDepartureDate(),
                registration.getUnitNumber(),
                data
        );
    }

    @Transactional
    public FnrhRegistration recordPmsSent(UUID id, int attemptsMade) {
        FnrhRegistration registration = get(id);
        registration.recordPmsSent(attemptsMade);
        fnrhRegistrationRepository.flush();
        auditService.record(AuditAction.UPDATE, AuditService.FNRH, id);
        return registration;
    }

    /** Marca o "erro de envio": todas as tentativas falharam. A FNRH continua confirmada e pode ser reenviada. */
    @Transactional
    public FnrhRegistration recordPmsError(UUID id, int attemptsMade) {
        FnrhRegistration registration = get(id);
        registration.recordPmsError(attemptsMade);
        fnrhRegistrationRepository.flush();
        auditService.record(AuditAction.UPDATE, AuditService.FNRH, id);
        return registration;
    }

    @Transactional(readOnly = true)
    public List<FnrhRegistration> list() {
        return fnrhRegistrationRepository.findAll();
    }

    @Transactional(readOnly = true)
    public FnrhRegistration get(UUID id) {
        return fnrhRegistrationRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("FNRH não encontrada."));
    }

    @Transactional
    public FnrhRegistration updateStatus(UUID id, FnrhStatus status) {
        FnrhRegistration registration = get(id);
        registration.changeStatus(status);
        fnrhRegistrationRepository.flush();
        return registration;
    }

    @Transactional
    public void delete(UUID id) {
        FnrhRegistration registration = get(id);
        fnrhRegistrationRepository.delete(registration);
        fnrhRegistrationRepository.flush();
    }
}
