package br.com.fastcheckin.domain.fnrh;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrows;

/** Dados da hospedagem da ficha (só o apartamento). Só dados sintéticos. */
class FnrhDetailsTest {

    @Test
    void emptyDetailsHaveNoData() {
        assertThat(FnrhDetails.EMPTY.hasAnyData()).isFalse();
        assertThat(new FnrhDetails("101").hasAnyData()).isTrue();
    }

    @Test
    void trimsTheUnitAndTurnsBlankIntoNull() {
        assertThat(new FnrhDetails(" 101 ").unitNumber()).isEqualTo("101");
        assertThat(new FnrhDetails("   ").unitNumber()).isNull();
        assertThat(new FnrhDetails(null).unitNumber()).isNull();
    }

    @Test
    void acceptsUpToTwentyCharactersInTheUnit() {
        assertThat(new FnrhDetails("12345678901234567890").unitNumber()).hasSize(20);
        assertThrows(IllegalArgumentException.class, () -> new FnrhDetails("123456789012345678901"));
    }
}
