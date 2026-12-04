import { cpfValido, mascaraData, dataParaIso, formatarCpf, formatarData, idade } from './src/imagem.js';
let falhas = 0; const ok = (c, m) => { console.log((c ? 'OK  ' : 'FALHOU ') + m); if (!c) falhas++; };

ok(cpfValido('123.456.789-09') && cpfValido('52998224725'), 'aceita CPFs com dígitos corretos');
ok(!cpfValido('123.456.789-00') && !cpfValido('111.111.111-11') && !cpfValido('1234') && !cpfValido(''), 'recusa dígito errado, repetidos e curtos');
ok(mascaraData('01021990') === '01/02/1990' && mascaraData('0102') === '01/02' && mascaraData('0') === '0' && mascaraData('01/02/19999') === '01/02/1999', 'máscara da data enquanto digita');
const hoje = new Date(2026, 11, 4);
ok(dataParaIso('01/02/1990', hoje) === '1990-02-01', 'data válida vira ISO');
ok(dataParaIso('31/02/1990', hoje) === '' && dataParaIso('00/01/1990', hoje) === '' && dataParaIso('01/13/1990', hoje) === '', 'recusa dia ou mês que não existe');
ok(dataParaIso('05/12/2026', hoje) === '' && dataParaIso('04/12/2026', hoje) === '2026-12-04', 'recusa data no futuro');
ok(dataParaIso('01/01/1850', hoje) === '' && dataParaIso('01/02/19', hoje) === '' && dataParaIso('', hoje) === '', 'recusa ano antigo e texto incompleto');
ok(formatarCpf('12345678909') === '123.456.789-09' && formatarData('1990-02-01') === '01/02/1990', 'formatações que já existiam continuam iguais');
ok(idade('1990-02-01', hoje) === 36 && idade('1990-12-05', hoje) === 35, 'idade conta o aniversário');
process.exit(falhas ? 1 : 0);
