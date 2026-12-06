// Regras do formulário de cadastro. Rode: npm.cmd test (na pasta site-fast-checkin)
import {
  VAZIO, cadastroFeito, guardar, limpar, obter, paraApi, validar, validarConfirmacao, validarEmail, validarSenha, validarUsuario,
} from './src/cadastro.js';

let falhas = 0;
const ok = (condicao, mensagem) => {
  console.log(`${condicao ? 'OK    ' : 'FALHOU'} ${mensagem}`);
  if (!condicao) falhas += 1;
};

const valido = { nome: 'Maria da Silva', email: 'maria@exemplo.com', usuario: 'maria.silva', senha: 'senha-segura-1', confirmacao: 'senha-segura-1', aceite: true };

ok(Object.keys(validar(valido)).length === 0, 'cadastro completo é aceito');
ok(Object.keys(validar(VAZIO)).length === 6, 'formulário vazio acusa os 6 campos');
ok(validar({ ...valido, nome: 'Ma' }).nome, 'nome curto é recusado');
ok(validarEmail('maria@exemplo') !== '' && validarEmail('maria exemplo.com') !== '' && validarEmail('a@b.co') === '', 'e-mail: precisa de arroba e domínio com ponto');
ok(validarUsuario('ma') !== '' && validarUsuario('ma ria') !== '' && validarUsuario('joão') !== '' && validarUsuario('maria_1.x-y') === '', 'usuário: 3+ caracteres, sem espaço nem acento');
ok(validarUsuario('a'.repeat(61)) !== '' && validarUsuario('a'.repeat(60)) === '', 'usuário: no máximo 60 caracteres');
ok(validarSenha('1234567') !== '' && validarSenha('12345678') === '' && validarSenha('x'.repeat(73)) !== '', 'senha: de 8 a 72 caracteres');
ok(validarConfirmacao('abc12345', 'abc12346') !== '' && validarConfirmacao('abc12345', 'abc12345') === '', 'confirmação precisa ser igual à senha');
ok(validar({ ...valido, aceite: false }).aceite, 'sem aceitar o uso dos dados não continua');

const corpo = paraApi({ ...valido, nome: '  Maria   da Silva ', email: ' Maria@Exemplo.com ', usuario: ' Maria.Silva ' }, 'anual');
ok(corpo.fullName === 'Maria da Silva' && corpo.email === 'maria@exemplo.com' && corpo.username === 'maria.silva', 'pedido da API: nome, e-mail e usuário normalizados');
ok(corpo.plan === 'anual' && corpo.acceptedTerms === true && corpo.password === 'senha-segura-1', 'pedido da API: plano, aceite e senha');
ok(!('cartao' in corpo) && !('numero' in corpo) && !('cvv' in corpo) && Object.keys(corpo).length === 6, 'pedido da API não leva nenhum dado de cartão');

limpar();
ok(!cadastroFeito() && obter() === null, 'sem cadastro guardado no início');
guardar(valido);
ok(cadastroFeito() && obter().usuario === 'maria.silva', 'cadastro guardado na memória');
limpar();
ok(!cadastroFeito() && obter() === null, 'limpar apaga o cadastro (e a senha)');

process.exit(falhas ? 1 : 0);
