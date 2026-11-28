package br.com.fastcheckin.domain.user;

/**
 * Perfis do sistema. ADMIN gerencia hotéis e usuários; RECEPCIONISTA opera os check-ins;
 * TOTEM é o perfil do autoatendimento: só faz o necessário para o check-in do hóspede
 * (não lista nem apaga hóspedes, estadias ou fichas, e não confirma nada).
 */
public enum UserRole {
    ADMIN,
    RECEPCIONISTA,
    TOTEM
}
