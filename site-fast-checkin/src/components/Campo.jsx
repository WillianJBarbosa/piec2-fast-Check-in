// Campo de formulário com rótulo, dica e mensagem de erro (usado no cadastro e no pagamento).
export default function Campo({ id, rotulo, erro, dica, ...entrada }) {
  const descricao = [dica ? `${id}-dica` : null, erro ? `${id}-erro` : null].filter(Boolean).join(' ') || undefined;
  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-neutral-800">{rotulo}</label>
      <input
        id={id}
        aria-invalid={erro ? 'true' : 'false'}
        aria-describedby={descricao}
        className={`mt-1 w-full rounded border bg-white px-4 py-3 text-base text-tinta outline-none focus:ring-2 ${
          erro ? 'border-red-600 focus:ring-red-600/30' : 'border-neutral-300 focus:border-ardosia focus:ring-ardosia/30'
        }`}
        {...entrada}
      />
      {dica && <p id={`${id}-dica`} className="mt-1 text-sm text-neutral-600">{dica}</p>}
      {erro && <p id={`${id}-erro`} role="alert" className="mt-1 text-sm text-red-700">{erro}</p>}
    </div>
  );
}
