-- Novo perfil TOTEM (autoatendimento do hóspede).
ALTER TABLE app_users DROP CONSTRAINT ck_app_users_role;
ALTER TABLE app_users ADD CONSTRAINT ck_app_users_role CHECK (role IN ('ADMIN', 'RECEPCIONISTA', 'TOTEM'));
