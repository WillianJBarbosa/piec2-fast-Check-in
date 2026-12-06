package br.com.fastcheckin.api;

import br.com.fastcheckin.domain.user.AppUser;
import br.com.fastcheckin.domain.user.SignupService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Cadastro público pelo site (M21). Endpoint aberto (sem token): o perfil do novo usuário é decidido pelo servidor
 * (ver SignupService), nunca pelo pedido, e a resposta não traz senha nem hash.
 */
@RestController
@RequestMapping("/api/v1/auth")
public class SignupController {

    private final SignupService signupService;

    public SignupController(SignupService signupService) {
        this.signupService = signupService;
    }

    public record SignupRequest(
            @NotBlank(message = "o nome é obrigatório")
            @Size(min = 3, max = 120, message = "o nome deve ter entre 3 e 120 caracteres")
            String fullName,
            @NotBlank(message = "o e-mail é obrigatório")
            @Email(message = "o e-mail é inválido")
            @Size(max = 160, message = "o e-mail deve ter no máximo 160 caracteres")
            String email,
            @NotBlank(message = "o usuário é obrigatório")
            @Size(min = 3, max = 60, message = "o usuário deve ter entre 3 e 60 caracteres")
            @Pattern(regexp = "[A-Za-z0-9._-]+", message = "o usuário aceita só letras, números, ponto, hífen e sublinhado")
            String username,
            @NotBlank(message = "a senha é obrigatória")
            @Size(min = 8, max = 72, message = "a senha deve ter entre 8 e 72 caracteres")
            String password,
            @NotBlank(message = "o plano é obrigatório")
            String plan,
            @AssertTrue(message = "é preciso aceitar o uso dos dados do cadastro")
            boolean acceptedTerms
    ) {
    }

    public record SignupResponse(String username, String role, String plan) {
    }

    @PostMapping("/signup")
    public ResponseEntity<SignupResponse> signup(@Valid @RequestBody SignupRequest request) {
        AppUser user = signupService.signup(
                request.fullName(), request.email(), request.username(), request.password(), request.plan());
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(new SignupResponse(user.getUsername(), user.getRole().name(), user.getPlan()));
    }
}
