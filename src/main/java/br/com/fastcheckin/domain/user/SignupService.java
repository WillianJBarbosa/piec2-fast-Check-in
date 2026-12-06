package br.com.fastcheckin.domain.user;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Locale;
import java.util.Set;

/**
 * Cadastro público pelo site (M21): quem se cadastra, escolhe um plano e paga (simulado no site) ganha um usuário
 * para entrar no painel. O perfil NUNCA vem do pedido: é sempre o configurado em app.signup.role (padrão
 * RECEPCIONISTA; ADMIN só se o dono do sistema configurar). TOTEM não é permitido. Nenhum dado de cartão chega aqui.
 * app.signup.enabled=false desliga o cadastro (responde 403).
 */
@Service
public class SignupService {

    /** Planos oferecidos no site (site-fast-checkin/src/content.js, planos.lista). */
    static final Set<String> PLANS = Set.of("mensal", "semestral", "anual");

    private static final int MIN_PASSWORD_LENGTH = 8;

    private final AppUserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final boolean enabled;
    private final UserRole role;

    public SignupService(AppUserRepository userRepository,
                         PasswordEncoder passwordEncoder,
                         @Value("${app.signup.enabled:true}") String enabled,
                         @Value("${app.signup.role:RECEPCIONISTA}") String role) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.enabled = enabled == null || enabled.isBlank() || !"false".equalsIgnoreCase(enabled.trim());
        this.role = parseRole(role);
    }

    private static UserRole parseRole(String value) {
        if (value == null || value.isBlank()) {
            return UserRole.RECEPCIONISTA;
        }
        UserRole parsed;
        try {
            parsed = UserRole.valueOf(value.trim().toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException exception) {
            throw new IllegalStateException("app.signup.role deve ser RECEPCIONISTA ou ADMIN.");
        }
        if (parsed == UserRole.TOTEM) {
            throw new IllegalStateException("app.signup.role deve ser RECEPCIONISTA ou ADMIN.");
        }
        return parsed;
    }

    @Transactional
    public AppUser signup(String fullName, String email, String username, String rawPassword, String plan) {
        if (!enabled) {
            throw new SignupException(403, "O cadastro pelo site está desativado.");
        }
        String name = fullName == null ? "" : fullName.trim().replaceAll("\\s+", " ");
        if (name.length() < 3) {
            throw new IllegalArgumentException("O nome é obrigatório.");
        }
        String mail = email == null ? "" : email.trim().toLowerCase(Locale.ROOT);
        if (mail.isEmpty() || !mail.contains("@")) {
            throw new IllegalArgumentException("Informe um e-mail válido.");
        }
        String login = username == null ? "" : username.trim().toLowerCase(Locale.ROOT);
        if (login.isEmpty()) {
            throw new IllegalArgumentException("O usuário é obrigatório.");
        }
        if (rawPassword == null || rawPassword.length() < MIN_PASSWORD_LENGTH) {
            throw new IllegalArgumentException("A senha deve ter pelo menos 8 caracteres.");
        }
        String chosenPlan = plan == null ? "" : plan.trim().toLowerCase(Locale.ROOT);
        if (!PLANS.contains(chosenPlan)) {
            throw new IllegalArgumentException("Escolha um dos planos disponíveis.");
        }
        if (userRepository.existsByUsername(login)) {
            throw new SignupException(409, "Esse usuário já existe. Escolha outro.");
        }
        if (userRepository.existsByEmail(mail)) {
            throw new SignupException(409, "Já existe uma conta com esse e-mail.");
        }
        return userRepository.saveAndFlush(
                new AppUser(login, passwordEncoder.encode(rawPassword), role, name, mail, chosenPlan));
    }
}
