package br.com.fastcheckin.api;

import br.com.fastcheckin.domain.user.AppUser;
import br.com.fastcheckin.domain.user.AppUserRepository;
import br.com.fastcheckin.domain.user.UserRole;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class SignupApiTest {

    private static final String PASSWORD = "senha-segura-123";

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private AppUserRepository userRepository;

    @BeforeEach
    void clean() {
        userRepository.deleteAll();
    }

    @AfterEach
    void cleanUp() {
        userRepository.deleteAll();
    }

    private static String body(String fullName, String email, String username, String password, String plan,
                               boolean acceptedTerms) {
        return "{\"fullName\":\"" + fullName + "\",\"email\":\"" + email + "\",\"username\":\"" + username
                + "\",\"password\":\"" + password + "\",\"plan\":\"" + plan
                + "\",\"acceptedTerms\":" + acceptedTerms + "}";
    }

    private static String validBody(String username, String email) {
        return body("Maria da Silva", email, username, PASSWORD, "mensal", true);
    }

    private String loginAndGetToken(String username, String password) throws Exception {
        MvcResult result = mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"" + username + "\",\"password\":\"" + password + "\"}"))
                .andExpect(status().isOk())
                .andReturn();
        return result.getResponse().getContentAsString().replaceAll(".*\"accessToken\":\"([^\"]+)\".*", "$1");
    }

    @Test
    void signupWithoutTokenCreatesAReceptionistWhoCanLogIn() throws Exception {
        mockMvc.perform(post("/api/v1/auth/signup")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(validBody("Maria.Silva", "Maria@Exemplo.com")))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.username").value("maria.silva"))
                .andExpect(jsonPath("$.role").value("RECEPCIONISTA"))
                .andExpect(jsonPath("$.plan").value("mensal"))
                .andExpect(jsonPath("$.password").doesNotExist())
                .andExpect(jsonPath("$.passwordHash").doesNotExist());

        AppUser saved = userRepository.findByUsername("maria.silva").orElseThrow();
        assertThat(saved.getEmail()).isEqualTo("maria@exemplo.com");
        assertThat(saved.getFullName()).isEqualTo("Maria da Silva");
        assertThat(saved.getPlan()).isEqualTo("mensal");
        assertThat(saved.isActive()).isTrue();
        assertThat(saved.getPasswordHash()).isNotEqualTo(PASSWORD).startsWith("$2");

        mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"maria.silva\",\"password\":\"" + PASSWORD + "\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.role").value("RECEPCIONISTA"));
    }

    @Test
    void theClientCannotChooseItsOwnRole() throws Exception {
        String withRole = validBody("hacker", "hacker@exemplo.com").replace("}", ",\"role\":\"ADMIN\"}");
        mockMvc.perform(post("/api/v1/auth/signup").contentType(MediaType.APPLICATION_JSON).content(withRole))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.role").value("RECEPCIONISTA"));
        assertThat(userRepository.findByUsername("hacker").orElseThrow().getRole()).isEqualTo(UserRole.RECEPCIONISTA);
    }

    @Test
    void aNewAccountDoesNotOpenTheAdminArea() throws Exception {
        mockMvc.perform(post("/api/v1/auth/signup")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(validBody("cliente", "cliente@exemplo.com")))
                .andExpect(status().isCreated());
        String token = loginAndGetToken("cliente", PASSWORD);

        mockMvc.perform(get("/api/v1/hotels").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk());
        mockMvc.perform(get("/api/v1/users").header("Authorization", "Bearer " + token))
                .andExpect(status().isForbidden());
    }

    @Test
    void duplicateUsernameOrEmailIsRejectedWith409() throws Exception {
        mockMvc.perform(post("/api/v1/auth/signup")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(validBody("maria", "maria@exemplo.com")))
                .andExpect(status().isCreated());

        mockMvc.perform(post("/api/v1/auth/signup")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(validBody("MARIA", "outra@exemplo.com")))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.message").value("Esse usuário já existe. Escolha outro."));

        mockMvc.perform(post("/api/v1/auth/signup")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(validBody("maria2", "Maria@Exemplo.com")))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.message").value("Já existe uma conta com esse e-mail."));

        assertThat(userRepository.count()).isEqualTo(1);
    }

    @Test
    void invalidDataIsRejectedWith400AndNothingIsSaved() throws Exception {
        String[] invalid = {
                body("Maria da Silva", "maria@exemplo.com", "maria", PASSWORD, "platina", true),
                body("Maria da Silva", "maria@exemplo.com", "maria", PASSWORD, "", true),
                body("Maria da Silva", "maria@exemplo.com", "maria", "curta", "mensal", true),
                body("Maria da Silva", "email-sem-arroba", "maria", PASSWORD, "mensal", true),
                body("Maria da Silva", "maria@exemplo.com", "ma ria", PASSWORD, "mensal", true),
                body("Maria da Silva", "maria@exemplo.com", "ma", PASSWORD, "mensal", true),
                body("Ma", "maria@exemplo.com", "maria", PASSWORD, "mensal", true),
                body("Maria da Silva", "maria@exemplo.com", "maria", PASSWORD, "mensal", false),
        };
        for (String content : invalid) {
            mockMvc.perform(post("/api/v1/auth/signup").contentType(MediaType.APPLICATION_JSON).content(content))
                    .andExpect(status().isBadRequest());
        }
        mockMvc.perform(post("/api/v1/auth/signup").contentType(MediaType.APPLICATION_JSON).content("{}"))
                .andExpect(status().isBadRequest());

        assertThat(userRepository.count()).isZero();
    }
}
