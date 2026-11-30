import { useId, useState, type ReactNode } from 'react'
import { baixar, paraCsv, type Celula } from '../dominio/csv'
import { comSinal, porcento, SEM_DADO, type Formatar } from '../dominio/formato'

export function Pagina({
  titulo,
  resumo,
  children,
}: {
  titulo: string
  resumo: string
  children: ReactNode
}) {
  return (
    <>
      <header className="cabecalho">
        <h1>{titulo}</h1>
        <p>{resumo}</p>
      </header>
      {children}
    </>
  )
}

export function Indicador({
  rotulo,
  valor,
  fonte,
  nota,
}: {
  rotulo: string
  valor: string
  /** Fonte e período: todo número mostra de onde veio. */
  fonte: string
  nota?: ReactNode
}) {
  return (
    <article className="indicador">
      <h3>{rotulo}</h3>
      <p className={valor === SEM_DADO ? 'valor ausente' : 'valor'}>{valor}</p>
      {nota && <p className="nota">{nota}</p>}
      <p className="fonte">{fonte}</p>
    </article>
  )
}

/** Seta e sinal acompanham a cor, que nunca é a única pista. */
export function Delta({
  valor,
  tipo = 'numero',
  contra,
  neutro = false,
}: {
  valor: number | null
  tipo?: 'numero' | 'porcento'
  contra: string
  /** Para medidas em que subir não é bom nem ruim por si só. */
  neutro?: boolean
}) {
  if (valor === null) return <>sem base de comparação</>
  const texto =
    tipo === 'numero' ? comSinal(valor) : `${valor > 0 ? '+' : ''}${porcento(valor)}`
  return (
    <>
      <span className={neutro || valor === 0 ? undefined : valor > 0 ? 'sobe' : 'desce'}>
        {valor > 0 ? '▲ ' : valor < 0 ? '▼ ' : ''}
        {texto}
      </span>{' '}
      {contra}
    </>
  )
}

export interface Coluna<T> {
  titulo: string
  valor: (linha: T) => Celula
  formatar?: Formatar
}

export function Tabela<T>({ colunas, linhas }: { colunas: Coluna<T>[]; linhas: T[] }) {
  return (
    <div className="rolagem" tabIndex={0} role="region" aria-label="Tabela de dados">
      <table>
        <thead>
          <tr>
            {colunas.map((c) => (
              <th key={c.titulo} scope="col" className={c.formatar && 'numero'}>
                {c.titulo}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {linhas.map((linha, i) => (
            <tr key={i}>
              {colunas.map((c) => {
                const valor = c.valor(linha)
                return (
                  <td
                    key={c.titulo}
                    className={c.formatar && (valor === null ? 'numero ausente' : 'numero')}
                  >
                    {c.formatar ? c.formatar(valor as number | null) : (valor ?? SEM_DADO)}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

/** Todo gráfico pode ser lido como tabela e baixado em CSV. */
export function Cartao<T>({
  titulo,
  fonte,
  nota,
  colunas,
  linhas,
  arquivo,
  largo,
  children,
}: {
  titulo: string
  fonte: string
  nota?: string
  colunas: Coluna<T>[]
  linhas: T[]
  arquivo: string
  largo?: boolean
  children?: ReactNode
}) {
  const [tabela, setTabela] = useState(false)
  const id = useId()
  return (
    <section className={largo ? 'cartao largo' : 'cartao'} aria-labelledby={id}>
      <header>
        <div>
          <h2 id={id}>{titulo}</h2>
          <p className="fonte">{fonte}</p>
        </div>
        <div className="acoes">
          {children && (
            <button
              type="button"
              className="botao-leve"
              aria-pressed={tabela}
              onClick={() => setTabela(!tabela)}
            >
              Tabela
            </button>
          )}
          <button
            type="button"
            className="botao-leve"
            onClick={() =>
              baixar(
                `${arquivo}.csv`,
                paraCsv(
                  colunas.map((c) => c.titulo),
                  linhas.map((l) => colunas.map((c) => c.valor(l))),
                ),
              )
            }
          >
            CSV
          </button>
        </div>
      </header>
      {children && !tabela ? children : <Tabela colunas={colunas} linhas={linhas} />}
      {nota && <p className="nota">{nota}</p>}
    </section>
  )
}

export function Escolha({
  rotulo,
  valor,
  opcoes,
  aoMudar,
}: {
  rotulo: string
  valor: string
  opcoes: { valor: string; nome: string }[]
  aoMudar: (valor: string) => void
}) {
  return (
    <label className="escolha">
      <span>{rotulo}</span>
      <select value={valor} onChange={(e) => aoMudar(e.target.value)}>
        {opcoes.map((o) => (
          <option key={o.valor} value={o.valor}>
            {o.nome}
          </option>
        ))}
      </select>
    </label>
  )
}

export interface Barra {
  chave: string
  nome: string
  valor: number | null
}

/** Barras horizontais em HTML: nome completo, valor na ponta e zero alinhado. */
export function Barras({
  barras,
  formatar,
  divergente = false,
}: {
  barras: Barra[]
  formatar: Formatar
  divergente?: boolean
}) {
  const comValor = barras
    .filter((b): b is Barra & { valor: number } => b.valor !== null)
    .sort((a, b) => b.valor - a.valor)
  const semValor = barras.filter((b) => b.valor === null)
  const maximo = Math.max(...comValor.map((b) => Math.abs(b.valor)), 1)

  return (
    <>
      <ul className={divergente ? 'barras divergente' : 'barras'}>
        {comValor.map((b) => (
          <li key={b.chave}>
            <span className="nome">{b.nome}</span>
            <span className="trilho" aria-hidden="true">
              <span
                className={b.valor < 0 ? 'barra negativa' : 'barra'}
                style={{
                  width: `${(Math.abs(b.valor) / maximo) * (divergente ? 50 : 100)}%`,
                  // Valor pequeno continua visível; zero não desenha barra
                  minWidth: b.valor === 0 ? 0 : 1,
                }}
              />
            </span>
            <span className="numero">{formatar(b.valor)}</span>
          </li>
        ))}
      </ul>
      {semValor.length > 0 && (
        <p className="nota">Sem dado nesta fonte: {semValor.map((b) => b.nome).join('; ')}.</p>
      )}
    </>
  )
}
