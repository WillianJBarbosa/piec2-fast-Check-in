-- Cria um usuário do Fast Check-in direto no PostgreSQL (ou redefine a senha e reativa, se o nome já existir).
-- Serve para o primeiro acesso, para quem esqueceu a senha ou quando não existe nenhum administrador.
--
-- COMO USAR (pgAdmin): abra o banco fast_checkin > Query Tool > cole este arquivo > edite os três valores
-- entre aspas logo abaixo (usuário, senha e perfil) > clique em Executar (F5).
-- Pelo PowerShell é mais simples: dê dois cliques em scripts\criar-usuario.bat, que pergunta tudo.
--
-- Regras da API: usuário de 3 a 60 caracteres (gravado em minúsculas), senha com pelo menos 8 caracteres e
-- perfil ADMIN, RECEPCIONISTA ou TOTEM. A senha é guardada como hash BCrypt, o mesmo formato que a API usa.
-- Depois de executar, APAGUE a senha deste arquivo (não deixe senha em arquivo versionado).

CREATE EXTENSION IF NOT EXISTS pgcrypto;   -- traz a função de hash BCrypt (se der "permission denied", rode como usuário postgres)

INSERT INTO app_users (id, username, password_hash, role, active, created_at)
VALUES (
    gen_random_uuid(),
    lower(btrim('admin')),                          -- <== usuário
    crypt('troque-esta-senha', gen_salt('bf', 10)), -- <== senha (mínimo 8 caracteres)
    'ADMIN',                                        -- <== perfil: ADMIN, RECEPCIONISTA ou TOTEM
    TRUE,
    now()
)
ON CONFLICT (username) DO UPDATE
    SET password_hash = EXCLUDED.password_hash,
        role          = EXCLUDED.role,
        active        = TRUE;

-- Confere: lista os usuários (a senha não aparece, só o formato do hash).
SELECT username AS usuario, role AS perfil, active AS ativo, left(password_hash, 7) AS formato_do_hash, created_at AS criado_em
FROM app_users
ORDER BY created_at;
