package br.com.fastcheckin.domain.ocr;

import java.util.List;
import java.util.Map;

/**
 * Falha ao ler o documento, com o status HTTP que a API deve devolver e um
 * código estável. As mensagens nunca trazem dados pessoais.
 *
 * Num documento lido pela metade, {@code partialData} leva os campos que o OCR
 * conseguiu ler, só para a API devolver ao próprio dispositivo que enviou o
 * documento (sem cache), e o hóspede digitar apenas o que faltou. Nunca vai para
 * mensagem nem para log.
 */
public class OcrException extends RuntimeException {

    private final int status;
    private final String code;
    private final List<String> details;
    private final Map<String, String> partialData;

    public OcrException(int status, String code, String message) {
        this(status, code, message, List.of());
    }

    public OcrException(int status, String code, String message, List<String> details) {
        this(status, code, message, details, Map.of());
    }

    public OcrException(int status, String code, String message, List<String> details, Map<String, String> partialData) {
        super(message);
        this.status = status;
        this.code = code;
        this.details = details;
        this.partialData = partialData == null ? Map.of() : Map.copyOf(partialData);
    }

    public int getStatus() {
        return status;
    }

    public String getCode() {
        return code;
    }

    public List<String> getDetails() {
        return details;
    }

    /** Campos lidos (fullName, cpf, dateOfBirth, documentType, documentNumber); vazio quando não há. */
    public Map<String, String> getPartialData() {
        return partialData;
    }
}
