package br.com.fastcheckin.domain.guest;

import br.com.fastcheckin.common.ResourceNotFoundException;
import br.com.fastcheckin.domain.audit.AuditAction;
import br.com.fastcheckin.domain.audit.AuditService;
import br.com.fastcheckin.domain.consent.ConsentPurpose;
import br.com.fastcheckin.domain.consent.ConsentService;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

@Service
public class GuestService {

    private final GuestRepository guestRepository;
    private final PersonalDataCipher personalDataCipher;
    private final ObjectMapper objectMapper;
    private final AuditService auditService;
    private final ConsentService consentService;

    public GuestService(
            GuestRepository guestRepository,
            PersonalDataCipher personalDataCipher,
            ObjectMapper objectMapper,
            AuditService auditService,
            ConsentService consentService
    ) {
        this.guestRepository = guestRepository;
        this.personalDataCipher = personalDataCipher;
        this.objectMapper = objectMapper;
        this.auditService = auditService;
        this.consentService = consentService;
    }

    /**
     * Cadastra o hóspede e registra o consentimento de CHECKIN_FNRH na mesma
     * transação. Quem chama garante que o hóspede consentiu (a API exige
     * {@code consentAccepted = true}).
     */
    @Transactional
    public Guest register(GuestPersonalData personalData) {
        Guest guest = guestRepository.save(new Guest(encrypt(personalData)));
        audit(AuditAction.CREATE, guest.getId());
        consentService.grant(guest.getId(), ConsentPurpose.CHECKIN_FNRH);
        return guest;
    }

    /** Toda leitura de dados pessoais gera um registro de auditoria. */
    @Transactional(readOnly = true)
    public GuestPersonalData getPersonalData(UUID guestId) {
        GuestPersonalData personalData = decrypt(findGuest(guestId));
        audit(AuditAction.READ, guestId);
        return personalData;
    }

    @Transactional(readOnly = true)
    public GuestView get(UUID guestId) {
        GuestView view = toView(findGuest(guestId));
        audit(AuditAction.READ, guestId);
        return view;
    }

    @Transactional(readOnly = true)
    public List<GuestView> list() {
        List<GuestView> views = guestRepository.findByAnonymizedAtIsNull().stream().map(this::toView).toList();
        views.forEach(view -> audit(AuditAction.READ, view.id()));
        return views;
    }

    @Transactional
    public GuestView update(UUID guestId, GuestPersonalData personalData) {
        Guest guest = findGuest(guestId);
        // Quem não envia o perfil (por exemplo, o totem corrigindo o nome) não apaga o que a
        // recepção já preencheu. Para limpar ou trocar o perfil, use updateProfile.
        GuestPersonalData toSave = personalData.profile().hasAnyData()
                ? personalData
                : personalData.withProfile(decrypt(guest).profile());
        guest.replacePersonalDataCiphertext(encrypt(toSave));
        guestRepository.flush();
        audit(AuditAction.UPDATE, guestId);
        return toView(guest);
    }

    /** Perfil completo (sem máscara), para a recepção editar. Toda leitura é auditada. */
    @Transactional(readOnly = true)
    public GuestProfile getProfile(UUID guestId) {
        GuestProfile profile = decrypt(findGuest(guestId)).profile();
        audit(AuditAction.READ, guestId);
        return profile;
    }

    /** Troca o perfil inteiro; nome, CPF e documento ficam como estão. Perfil vazio limpa os extras. */
    @Transactional
    public GuestView updateProfile(UUID guestId, GuestProfile profile) {
        Guest guest = findGuest(guestId);
        guest.replacePersonalDataCiphertext(encrypt(decrypt(guest).withProfile(profile)));
        guestRepository.flush();
        audit(AuditAction.UPDATE, guestId);
        return toView(guest);
    }

    @Transactional
    public void delete(UUID guestId) {
        Guest guest = findGuest(guestId);
        guestRepository.delete(guest);
        guestRepository.flush();
        audit(AuditAction.DELETE, guestId);
    }

    private void audit(AuditAction action, UUID guestId) {
        auditService.record(action, AuditService.GUEST, guestId);
    }

    private Guest findGuest(UUID guestId) {
        Guest guest = guestRepository.findById(guestId)
                .orElseThrow(() -> new ResourceNotFoundException("Hóspede não encontrado."));
        if (guest.isAnonymized()) {
            throw new ResourceNotFoundException("Os dados deste hóspede foram removidos por prazo de retenção.");
        }
        return guest;
    }

    private GuestView toView(Guest guest) {
        return new GuestView(guest.getId(), decrypt(guest), guest.getCreatedAt());
    }

    private String encrypt(GuestPersonalData personalData) {
        try {
            return personalDataCipher.encrypt(objectMapper.writeValueAsString(personalData));
        } catch (JsonProcessingException exception) {
            throw new IllegalStateException("Não foi possível serializar os dados do hóspede.", exception);
        }
    }

    private GuestPersonalData decrypt(Guest guest) {
        try {
            String json = personalDataCipher.decrypt(guest.getPersonalDataCiphertext());
            return objectMapper.readValue(json, GuestPersonalData.class);
        } catch (JsonProcessingException exception) {
            throw new IllegalStateException("Não foi possível ler os dados do hóspede armazenados.", exception);
        }
    }
}
