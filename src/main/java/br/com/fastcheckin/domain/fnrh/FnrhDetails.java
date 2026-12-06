package br.com.fastcheckin.domain.fnrh;

/**
 * Dados da hospedagem que a ficha guarda: o apartamento (unidade habitacional, UH)
 * em que o hóspede vai ficar. Fica numa coluna da própria FNRH (não identifica a
 * pessoa). Opcional, para não quebrar o check-in do totem: a recepção preenche.
 */
public record FnrhDetails(String unitNumber) {

    public static final FnrhDetails EMPTY = new FnrhDetails(null);

    public FnrhDetails {
        if (unitNumber != null) {
            unitNumber = unitNumber.trim();
            if (unitNumber.isEmpty()) {
                unitNumber = null;
            } else if (unitNumber.length() > 20) {
                throw new IllegalArgumentException("O apartamento deve ter no máximo 20 caracteres.");
            }
        }
    }

    /** Verdadeiro quando o apartamento foi preenchido. */
    public boolean hasAnyData() {
        return unitNumber != null;
    }
}
