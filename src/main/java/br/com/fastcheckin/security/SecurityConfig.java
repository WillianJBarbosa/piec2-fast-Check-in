package br.com.fastcheckin.security;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationConverter;
import org.springframework.security.oauth2.server.resource.authentication.JwtGrantedAuthoritiesConverter;
import org.springframework.security.web.SecurityFilterChain;

/**
 * Regras de acesso: sem token a API responde 401; com o perfil errado, 403.
 * A ordem das regras importa: vale a primeira que combina.
 * Somente /api/v1/health, o login e o cadastro pelo site (/api/v1/auth/signup) são públicos.
 */
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {
        http
                .csrf(AbstractHttpConfigurer::disable)
                .sessionManagement(session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
                .authorizeHttpRequests(requests -> requests
                        .requestMatchers("/api/v1/health", "/api/v1/auth/login", "/api/v1/auth/signup").permitAll()
                        .requestMatchers("/api/v1/users/**", "/api/v1/audit/**", "/api/v1/privacy/**").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.GET, "/api/v1/hotels/**").hasAnyRole("ADMIN", "RECEPCIONISTA", "TOTEM")
                        .requestMatchers("/api/v1/hotels/**").hasRole("ADMIN")
                        // TOTEM: somente o que o check-in do hóspede usa. Não lista, não apaga e não confirma nada.
                        .requestMatchers(HttpMethod.POST, "/api/v1/stays", "/api/v1/guests", "/api/v1/fnrh-registrations",
                                "/api/v1/fnrh-registrations/from-document", "/api/v1/fnrh-registrations/*/face-check",
                                "/api/v1/guests/*/consents")
                        .hasAnyRole("ADMIN", "RECEPCIONISTA", "TOTEM")
                        .requestMatchers(HttpMethod.GET, "/api/v1/fnrh-registrations/*").hasAnyRole("ADMIN", "RECEPCIONISTA", "TOTEM")
                        .requestMatchers(HttpMethod.PUT, "/api/v1/guests/*").hasAnyRole("ADMIN", "RECEPCIONISTA", "TOTEM")
                        .requestMatchers("/api/v1/guests/**", "/api/v1/stays/**", "/api/v1/fnrh-registrations/**")
                        .hasAnyRole("ADMIN", "RECEPCIONISTA")
                        .anyRequest().authenticated())
                .oauth2ResourceServer(oauth2 -> oauth2.jwt(jwt -> jwt.jwtAuthenticationConverter(jwtAuthenticationConverter())));
        return http.build();
    }

    @Bean
    PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    private JwtAuthenticationConverter jwtAuthenticationConverter() {
        JwtGrantedAuthoritiesConverter authorities = new JwtGrantedAuthoritiesConverter();
        authorities.setAuthoritiesClaimName("roles");
        authorities.setAuthorityPrefix("ROLE_");
        JwtAuthenticationConverter converter = new JwtAuthenticationConverter();
        converter.setJwtGrantedAuthoritiesConverter(authorities);
        return converter;
    }
}
