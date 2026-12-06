-- Cadastro pelo site (M21): dados de quem se cadastrou e plano escolhido. Ficam nulos nos usuarios criados pelo painel.
ALTER TABLE app_users ADD COLUMN full_name VARCHAR(120);
ALTER TABLE app_users ADD COLUMN email VARCHAR(160);
ALTER TABLE app_users ADD COLUMN plan VARCHAR(30);
ALTER TABLE app_users ADD CONSTRAINT uq_app_users_email UNIQUE (email);
