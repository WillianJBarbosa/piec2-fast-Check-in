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
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * O perfil TOTEM faz só o necessário para o check-in do hóspede: o que ele não pode usar responde 403.
 * Nas rotas permitidas, o corpo de propósito é inválido: o que importa é que a resposta não seja 401 nem 403.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class TotemAccessApiTest {

    private static final String PASSWORD = "senha-teste-123";

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private AppUserRepository userRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @BeforeEach
    void createUsers() {
        userRepository.deleteAll();
        userRepository.saveAndFlush(new AppUser("admin", passwordEncoder.encode(PASSWORD), UserRole.ADMIN));
        userRepository.saveAndFlush(new AppUser("totem", passwordEncoder.encode(PASSWORD), UserRole.TOTEM));
    }

    @AfterEach
    void cleanUp() {
        userRepository.deleteAll();
    }

    private String tokenOf(String username) throws Exception {
        MvcResult result = mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"" + username + "\",\"password\":\"" + PASSWORD + "\"}"))
                .andExpect(status().isOk())
                .andReturn();
        String json = result.getResponse().getContentAsString();
        return "Bearer " + json.replaceAll(".*\"accessToken\":\"([^\"]+)\".*", "$1");
    }

    private void assertAllowed(MockHttpServletRequestBuilder request) throws Exception {
        int status = mockMvc.perform(request.header("Authorization", tokenOf("totem"))
                        .contentType(MediaType.APPLICATION_JSON).content("{}"))
                .andReturn().getResponse().getStatus();
        assertNotEquals(401, status);
        assertNotEquals(403, status);
    }

    private void assertForbidden(MockHttpServletRequestBuilder request) throws Exception {
        mockMvc.perform(request.header("Authorization", tokenOf("totem"))
                        .contentType(MediaType.APPLICATION_JSON).content("{}"))
                .andExpect(status().isForbidden());
    }

    @Test
    void adminCanCreateATotemUser() throws Exception {
        mockMvc.perform(post("/api/v1/users")
                        .header("Authorization", tokenOf("admin"))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"totem-2\",\"password\":\"senha-12345\",\"role\":\"TOTEM\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.role").value("TOTEM"));
    }

    @Test
    void totemCanUseTheCheckInRoutes() throws Exception {
        UUID id = UUID.randomUUID();
        assertAllowed(get("/api/v1/hotels"));
        assertAllowed(post("/api/v1/stays"));
        assertAllowed(post("/api/v1/guests"));
        assertAllowed(post("/api/v1/fnrh-registrations"));
        assertAllowed(post("/api/v1/fnrh-registrations/from-document"));
        assertAllowed(post("/api/v1/fnrh-registrations/" + id + "/face-check"));
        assertAllowed(post("/api/v1/guests/" + id + "/consents"));
        assertAllowed(get("/api/v1/fnrh-registrations/" + id));
        assertAllowed(put("/api/v1/guests/" + id));
    }

    @Test
    void totemCannotListPersonalData() throws Exception {
        assertForbidden(get("/api/v1/guests"));
        assertForbidden(get("/api/v1/guests/" + UUID.randomUUID()));
        assertForbidden(get("/api/v1/stays"));
        assertForbidden(get("/api/v1/fnrh-registrations"));
        assertForbidden(get("/api/v1/guests/" + UUID.randomUUID() + "/consents"));
    }

    @Test
    void totemCannotDeleteOrConfirmAnything() throws Exception {
        UUID id = UUID.randomUUID();
        assertForbidden(delete("/api/v1/guests/" + id));
        assertForbidden(delete("/api/v1/stays/" + id));
        assertForbidden(delete("/api/v1/fnrh-registrations/" + id));
        assertForbidden(delete("/api/v1/guests/" + id + "/consents/BIOMETRIA_FACIAL"));
        assertForbidden(post("/api/v1/fnrh-registrations/" + id + "/confirm"));
        assertForbidden(post("/api/v1/fnrh-registrations/" + id + "/face-check/confirm"));
        assertForbidden(put("/api/v1/fnrh-registrations/" + id));
    }

    @Test
    void totemCannotManageHotelsUsersOrAudit() throws Exception {
        assertForbidden(post("/api/v1/hotels"));
        assertForbidden(delete("/api/v1/hotels/" + UUID.randomUUID()));
        assertForbidden(get("/api/v1/users"));
        assertForbidden(post("/api/v1/users"));
        assertForbidden(get("/api/v1/audit"));
        assertForbidden(post("/api/v1/privacy/retention/run"));
    }
}
