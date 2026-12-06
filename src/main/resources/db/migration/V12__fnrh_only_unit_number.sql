-- A ficha FNRH ficou so com o apartamento (unit_number) da hospedagem: motivo da
-- viagem, meio de transporte e numero de hospedes (criados na V11) deixam de existir.
ALTER TABLE fnrh_registrations DROP CONSTRAINT ck_fnrh_guests_count;
ALTER TABLE fnrh_registrations DROP COLUMN travel_reason;
ALTER TABLE fnrh_registrations DROP COLUMN transport;
ALTER TABLE fnrh_registrations DROP COLUMN guests_count;
