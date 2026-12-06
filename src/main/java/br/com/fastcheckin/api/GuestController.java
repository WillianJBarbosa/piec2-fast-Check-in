package br.com.fastcheckin.api;

import br.com.fastcheckin.domain.consent.ConsentRequiredException;
import br.com.fastcheckin.domain.guest.DocumentType;
import br.com.fastcheckin.domain.guest.GuestPersonalData;
import br.com.fastcheckin.domain.guest.GuestProfile;
import br.com.fastcheckin.domain.guest.GuestService;
import br.com.fastcheckin.domain.guest.GuestView;
import br.com.fastcheckin.domain.guest.Place;
import br.com.fastcheckin.domain.guest.Sex;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Past;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.support.ServletUriComponentsBuilder;

import java.net.URI;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

/**
 * Rotas administrativas de hóspedes. As respostas nunca trazem o texto cifrado
 * nem CPF e documento completos: ficam mascarados. Exige login (ADMIN ou
 * RECEPCIONISTA); cadastro exige o consentimento do hóspede.
 */
@RestController
@RequestMapping("/api/v1/guests")
public class GuestController {

    private final GuestService guestService;

    public GuestController(GuestService guestService) {
        this.guestService = guestService;
    }

    public record PlaceRequest(
            @Size(max = 60, message = "o país deve ter no máximo 60 caracteres")
            String country,
            @Size(max = 60, message = "o estado deve ter no máximo 60 caracteres")
            String state,
            @Size(max = 80, message = "a cidade deve ter no máximo 80 caracteres")
            String city
    ) {

        Place toPlace() {
            return new Place(country, state, city);
        }
    }

    /** Dados extras da FNRH completa. Tudo é opcional. */
    public record ProfileRequest(
            Sex sex,
            @Size(max = 60, message = "a nacionalidade deve ter no máximo 60 caracteres")
            String nationality,
            @Email(message = "o e-mail é inválido")
            @Size(max = 120, message = "o e-mail deve ter no máximo 120 caracteres")
            String email,
            @Pattern(regexp = "^$|^[0-9+()\\-\\s]{8,20}$",
                    message = "o telefone deve ter de 8 a 20 caracteres, só com números, espaço, +, - e parênteses")
            String phone,
            @Size(max = 30, message = "o órgão expedidor deve ter no máximo 30 caracteres")
            String documentIssuer,
            @Pattern(regexp = "^$|^\\d{5}-?\\d{3}$", message = "o CEP deve ter 8 dígitos, como 13000-000")
            String postalCode,
            @Valid PlaceRequest origin,
            @Valid PlaceRequest destination
    ) {

        GuestProfile toProfile() {
            return new GuestProfile(sex, nationality, email, phone, documentIssuer,
                    postalCode, place(origin), place(destination));
        }

        private static Place place(PlaceRequest request) {
            return request == null ? Place.EMPTY : request.toPlace();
        }
    }

    public record GuestRequest(
            @NotBlank(message = "o nome do hóspede é obrigatório")
            @Size(max = 200, message = "o nome deve ter no máximo 200 caracteres")
            String fullName,
            @NotBlank(message = "o CPF é obrigatório")
            @Pattern(regexp = "\\d{11}", message = "o CPF deve ter 11 dígitos, sem pontos ou traço")
            String cpf,
            @NotNull(message = "a data de nascimento é obrigatória")
            @Past(message = "a data de nascimento deve estar no passado")
            LocalDate dateOfBirth,
            @NotNull(message = "o tipo do documento é obrigatório (RG ou CNH)")
            DocumentType documentType,
            @NotBlank(message = "o número do documento é obrigatório")
            @Size(max = 30, message = "o número do documento deve ter no máximo 30 caracteres")
            String documentNumber,
            Boolean consentAccepted,
            @Valid ProfileRequest profile
    ) {

        GuestPersonalData toPersonalData() {
            return new GuestPersonalData(fullName, cpf, dateOfBirth, documentType, documentNumber,
                    profile == null ? GuestProfile.EMPTY : profile.toProfile());
        }
    }

    /** Perfil como aparece nas listas: e-mail, telefone e CEP mascarados. */
    public record ProfileSummary(
            Sex sex,
            String nationality,
            String emailMasked,
            String phoneMasked,
            String documentIssuer,
            String postalCodeMasked,
            Place origin,
            Place destination
    ) {

        static ProfileSummary from(GuestProfile profile) {
            return new ProfileSummary(
                    profile.sex(),
                    profile.nationality(),
                    maskEmail(profile.email()),
                    profile.phone() == null ? null : GuestResponse.maskKeepingLast(profile.phone(), 4),
                    profile.documentIssuer(),
                    profile.postalCode() == null ? null : "*****-" + profile.postalCode().substring(5),
                    profile.origin(),
                    profile.destination()
            );
        }

        static String maskEmail(String email) {
            if (email == null) {
                return null;
            }
            int at = email.indexOf('@');
            return at < 1 ? "***" : email.charAt(0) + "***" + email.substring(at);
        }
    }

    public record GuestResponse(
            UUID id,
            String fullName,
            String cpfMasked,
            LocalDate dateOfBirth,
            DocumentType documentType,
            String documentNumberMasked,
            ProfileSummary profile,
            Instant createdAt
    ) {

        static GuestResponse from(GuestView view) {
            GuestPersonalData data = view.personalData();
            return new GuestResponse(
                    view.id(),
                    data.fullName(),
                    maskCpf(data.cpf()),
                    data.dateOfBirth(),
                    data.documentType(),
                    maskKeepingLast(data.documentNumber(), 3),
                    ProfileSummary.from(data.profile()),
                    view.createdAt()
            );
        }

        static String maskCpf(String cpf) {
            if (cpf == null || cpf.length() != 11) {
                return maskKeepingLast(cpf, 2);
            }
            return "***.***.***-" + cpf.substring(9);
        }

        static String maskKeepingLast(String value, int visible) {
            if (value == null || value.isEmpty()) {
                return "";
            }
            int hidden = Math.max(0, value.length() - visible);
            return "*".repeat(hidden) + value.substring(hidden);
        }
    }

    @PostMapping
    public ResponseEntity<GuestResponse> create(@Valid @RequestBody GuestRequest request) {
        if (!Boolean.TRUE.equals(request.consentAccepted())) {
            throw new ConsentRequiredException(
                    "O consentimento do hóspede é obrigatório para cadastrar os dados (consentAccepted = true)."
            );
        }
        UUID id = guestService.register(request.toPersonalData()).getId();
        URI location = ServletUriComponentsBuilder.fromCurrentRequest()
                .path("/{id}")
                .buildAndExpand(id)
                .toUri();
        return ResponseEntity.created(location).body(GuestResponse.from(guestService.get(id)));
    }

    @GetMapping
    public List<GuestResponse> list() {
        return guestService.list().stream().map(GuestResponse::from).toList();
    }

    @GetMapping("/{id}")
    public GuestResponse get(@PathVariable UUID id) {
        return GuestResponse.from(guestService.get(id));
    }

    @PutMapping("/{id}")
    public GuestResponse update(@PathVariable UUID id, @Valid @RequestBody GuestRequest request) {
        return GuestResponse.from(guestService.update(id, request.toPersonalData()));
    }

    /**
     * Perfil completo (sem máscara) para a recepção editar a ficha FNRH. A leitura é
     * auditada e a resposta não deve ser guardada em cache. O TOTEM não acessa esta rota.
     */
    @GetMapping("/{id}/profile")
    public ResponseEntity<GuestProfile> getProfile(@PathVariable UUID id) {
        return ResponseEntity.ok()
                .cacheControl(CacheControl.noStore())
                .body(guestService.getProfile(id));
    }

    /** Troca o perfil inteiro (um corpo vazio limpa os dados extras). Nome, CPF e documento não mudam. */
    @PutMapping("/{id}/profile")
    public GuestResponse updateProfile(@PathVariable UUID id, @Valid @RequestBody ProfileRequest request) {
        return GuestResponse.from(guestService.updateProfile(id, request.toProfile()));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable UUID id) {
        guestService.delete(id);
        return ResponseEntity.noContent().build();
    }
}
