-- M20: envio da FNRH confirmada ao PMS (sistema do hotel). Guarda só a situação
-- do envio (NOT_SENT, SENT ou SEND_ERROR), quantas tentativas foram feitas e
-- quando o PMS recebeu. Nenhum dado pessoal é gravado aqui.
ALTER TABLE fnrh_registrations ADD COLUMN pms_status VARCHAR(20) NOT NULL DEFAULT 'NOT_SENT';
ALTER TABLE fnrh_registrations ADD COLUMN pms_attempts INTEGER NOT NULL DEFAULT 0;
ALTER TABLE fnrh_registrations ADD COLUMN pms_sent_at TIMESTAMP WITH TIME ZONE;
