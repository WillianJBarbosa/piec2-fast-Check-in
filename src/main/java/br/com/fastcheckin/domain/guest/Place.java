package br.com.fastcheckin.domain.guest;

import java.util.Locale;

/**
 * País, estado (UF) e cidade, como a FNRH oficial registra a residência, a
 * procedência e o destino do hóspede. Texto livre: o sistema não valida contra
 * as tabelas do Banco Central (países) e do IBGE (estados e municípios).
 */
public record Place(String country, String state, String city) {

    public static final Place EMPTY = new Place(null, null, null);

    public Place {
        country = clean(country);
        state = clean(state);
        if (state != null && state.length() == 2) {
            state = state.toUpperCase(Locale.ROOT); // UF sempre em maiúsculas
        }
        city = clean(city);
    }

    /** Verdadeiro quando pelo menos um dos três campos foi preenchido. */
    public boolean hasAnyData() {
        return country != null || state != null || city != null;
    }

    /** Tira espaços das pontas; texto vazio vira nulo. */
    static String clean(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }
}
