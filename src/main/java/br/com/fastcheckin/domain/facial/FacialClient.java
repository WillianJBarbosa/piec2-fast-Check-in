package br.com.fastcheckin.domain.facial;

/** Porta para o serviço facial (ver facial-servico). */
public interface FacialClient {

    /**
     * Envia a foto do documento e a selfie e devolve o resultado da comparação.
     *
     * @throws FacialException quando o serviço recusa as imagens, está fora do ar ou demora demais
     */
    FacialComparison compare(byte[] documentImage, byte[] selfieImage);

    /**
     * Igual a {@link #compare(byte[], byte[])}, com uma segunda selfie de prova de vida (rosto virado).
     * Se o serviço não confirmar o movimento, um resultado compatível volta como "revisar".
     * A implementação padrão ignora a segunda foto, para clientes que ainda não a usam.
     */
    default FacialComparison compare(byte[] documentImage, byte[] selfieImage, byte[] movementImage) {
        return compare(documentImage, selfieImage);
    }
}
