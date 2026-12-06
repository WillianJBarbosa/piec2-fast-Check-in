package br.com.fastcheckin.domain.guest;

/**
 * Sexo do hóspede: "M" (masculino), "F" (feminino) ou "O" (outro).
 *
 * <p>A FNRH oficial do MTur só aceita "M" ou "F" (campo snsexo); o "O" existe neste
 * projeto para a recepção não ter de escolher uma opção que não vale para o hóspede.
 * Numa integração real com o MTur seria preciso decidir o que enviar nesse caso.
 */
public enum Sex {
    M,
    F,
    O
}
