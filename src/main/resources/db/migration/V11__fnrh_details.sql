-- Ficha FNRH completa: dados da hospedagem que a ficha oficial do MTur pede.
-- Todos opcionais (fichas antigas e check-ins do totem ficam com NULL).
-- Os dados pessoais extras (sexo, contato, residencia, procedencia e destino)
-- nao ganham colunas: seguem cifrados dentro do JSON de guests.personal_data_ciphertext.
ALTER TABLE fnrh_registrations ADD COLUMN travel_reason VARCHAR(30);
ALTER TABLE fnrh_registrations ADD COLUMN transport VARCHAR(30);
ALTER TABLE fnrh_registrations ADD COLUMN guests_count INTEGER;
ALTER TABLE fnrh_registrations ADD COLUMN unit_number VARCHAR(20);
ALTER TABLE fnrh_registrations ADD CONSTRAINT ck_fnrh_guests_count
    CHECK (guests_count IS NULL OR (guests_count BETWEEN 1 AND 99));
