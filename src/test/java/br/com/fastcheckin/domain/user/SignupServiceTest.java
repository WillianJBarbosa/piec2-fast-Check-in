package br.com.fastcheckin.domain.user;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/** Configuração do cadastro público: desligar e o perfil permitido (sem subir o Spring). */
class SignupServiceTest {

    @Test
    void disabledSignupAnswers403BeforeTouchingAnything() {
        SignupService service = new SignupService(null, null, "false", null);

        assertThatThrownBy(() -> service.signup("Maria da Silva", "maria@exemplo.com", "maria", "senha-segura-123", "mensal"))
                .isInstanceOf(SignupException.class)
                .satisfies(exception -> assertThat(((SignupException) exception).getStatus()).isEqualTo(403));
    }

    @Test
    void theTotemProfileOrAnUnknownOneCannotBeUsedForSignup() {
        assertThatThrownBy(() -> new SignupService(null, null, "true", "TOTEM"))
                .isInstanceOf(IllegalStateException.class);
        assertThatThrownBy(() -> new SignupService(null, null, "true", "DONO"))
                .isInstanceOf(IllegalStateException.class);
    }

    @Test
    void emptyOrAdminSettingsAreAccepted() {
        assertThatCode(() -> new SignupService(null, null, "", "")).doesNotThrowAnyException();
        assertThatCode(() -> new SignupService(null, null, "true", " admin ")).doesNotThrowAnyException();
        assertThatCode(() -> new SignupService(null, null, "true", "recepcionista")).doesNotThrowAnyException();
    }

    @Test
    void thePlansMatchTheOnesOfferedOnTheSite() {
        assertThat(SignupService.PLANS).containsExactlyInAnyOrder("mensal", "semestral", "anual");
    }
}
