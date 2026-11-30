const inteiro = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })
const umaCasa = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })
const duasCasas = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })
const reais = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const reaisInteiros = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
  maximumFractionDigits: 0,
})
const compacto = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 1 })
const dataHora = new Intl.DateTimeFormat('pt-BR', {
  dateStyle: 'short',
  timeStyle: 'short',
  timeZone: 'America/Sao_Paulo',
})

export const SEM_DADO = 'sem dado'
export type Numero = number | null | undefined
export type Formatar = (valor: Numero) => string

const ou =
  (formatar: (valor: number) => string): Formatar =>
  (valor) =>
    valor === null || valor === undefined ? SEM_DADO : formatar(valor)

export const numero = ou((v) => inteiro.format(v))
export const decimal = ou((v) => duasCasas.format(v))
export const dinheiro = ou((v) => reais.format(v))
export const dinheiroInteiro = ou((v) => reaisInteiros.format(v))
export const porcento = ou((v) =>
  v !== 0 && Math.abs(v) < 0.05 ? 'menos de 0,1%' : `${umaCasa.format(v)}%`,
)
export const curto = ou((v) => (Math.abs(v) < 10_000 ? umaCasa.format(v) : compacto.format(v)))
export const comSinal = ou((v) => (v > 0 ? `+${inteiro.format(v)}` : inteiro.format(v)))
export const bilhoes = ou((v) => `R$ ${umaCasa.format(v / 1_000_000_000)} bi`)

const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

/** "2026-09" vira "set/2026"; um ano fica como está. */
export function periodo(valor: string | null | undefined): string {
  if (!valor) return SEM_DADO
  const [ano, mes] = valor.split('-')
  const nome = mes ? MESES[Number(mes) - 1] : undefined
  return nome ? `${nome}/${ano}` : valor
}

export function instante(iso: string | null | undefined): string {
  return iso ? dataHora.format(new Date(iso)) : SEM_DADO
}
