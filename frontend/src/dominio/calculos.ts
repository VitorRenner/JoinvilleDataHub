import type { Caged, CagedMes, Cempre, Ibge, Rfb } from '../api/tipos'
import { SETORES, TOTAL, letraDoSetor } from './setores'

export function unicos(valores: string[]): string[] {
  return [...new Set(valores)].sort()
}

export function ultimo<T>(lista: T[]): T | undefined {
  return lista[lista.length - 1]
}

function mesAnterior(competencia: string, quantos = 1): string {
  const [ano, mes] = competencia.split('-').map(Number) as [number, number]
  const indice = ano * 12 + (mes - 1) - quantos
  return `${Math.floor(indice / 12)}-${String((indice % 12) + 1).padStart(2, '0')}`
}

/** Os 12 meses que terminam em `fim`; null se a série não tiver todos. */
export function janelaDe12Meses(competencias: string[], fim: string): string[] | null {
  const janela = Array.from({ length: 12 }, (_, i) => mesAnterior(fim, 11 - i))
  const existentes = new Set(competencias)
  return janela.every((mes) => existentes.has(mes)) ? janela : null
}

export function somar(meses: CagedMes[]): Omit<CagedMes, 'competencia'> {
  return meses.reduce(
    (soma, mes) => ({
      admissoes: soma.admissoes + mes.admissoes,
      demissoes: soma.demissoes + mes.demissoes,
      saldo: soma.saldo + mes.saldo,
    }),
    { admissoes: 0, demissoes: 0, saldo: 0 },
  )
}

export function acumular(meses: CagedMes[]): (CagedMes & { acumulado: number })[] {
  let acumulado = 0
  return meses.map((mes) => ({ ...mes, acumulado: (acumulado += mes.saldo) }))
}

export function entre<T extends { competencia: string }>(
  linhas: T[],
  inicio: string,
  fim: string,
): T[] {
  return linhas.filter((l) => l.competencia >= inicio && l.competencia <= fim)
}

/** Variação percentual; null quando não há base de comparação. */
export function variacao(atual: number | null, anterior: number | null): number | null {
  if (atual === null || anterior === null || anterior === 0) return null
  return ((atual - anterior) / Math.abs(anterior)) * 100
}

export function parte(valor: number | null, total: number | null): number | null {
  return valor === null || !total ? null : (valor / total) * 100
}

/** Soma do CAGED por setor; setor sem nenhuma linha fica de fora. */
export function cagedPorSetor(linhas: Caged[]) {
  const porLetra = new Map<string, Caged[]>()
  for (const linha of linhas) {
    const letra = letraDoSetor(linha.setor)
    if (letra) porLetra.set(letra, [...(porLetra.get(letra) ?? []), linha])
  }
  return [...porLetra].map(([letra, doSetor]) => ({ letra, ...somar(doSetor) }))
}

/** Sem pessoal ocupado, o IBGE publica salário 0: não é um salário real. */
export function salarioReal(linha: Cempre): number | null {
  return linha.pessoal_ocupado === 0 && linha.salario_medio === 0 ? null : linha.salario_medio
}

export function doTotal<T extends { setor: string }>(linhas: T[]): T[] {
  return linhas.filter((l) => l.setor === TOTAL)
}

export function dosSetores<T extends { setor: string }>(linhas: T[]): T[] {
  return linhas.filter((l) => letraDoSetor(l.setor) !== null)
}

export interface LinhaIbge {
  ano: string
  populacao: number | null
  /** Em reais (a API publica em mil reais). */
  pib: number | null
  participacao: number | null
  pibPorHabitante: number | null
}

/** Uma linha por ano do primeiro ao último, com null onde não houve publicação. */
export function ibgePorAno(linhas: Ibge[]): LinhaIbge[] {
  const anos = unicos(linhas.map((l) => l.ano)).map(Number)
  if (anos.length === 0) return []
  const valor = (ano: string, indicador: string) =>
    linhas.find((l) => l.ano === ano && l.indicador === indicador)?.valor ?? null

  return Array.from({ length: anos[anos.length - 1]! - anos[0]! + 1 }, (_, i) => {
    const ano = String(anos[0]! + i)
    const populacao = valor(ano, 'populacao_estimada')
    const milReais = valor(ano, 'pib')
    const pib = milReais === null ? null : milReais * 1000
    return {
      ano,
      populacao,
      pib,
      participacao: valor(ano, 'participacao_pib_sc'),
      pibPorHabitante: pib !== null && populacao ? pib / populacao : null,
    }
  })
}

export function maisRecente(
  linhas: LinhaIbge[],
  campo: Exclude<keyof LinhaIbge, 'ano'>,
): { ano: string; valor: number } | null {
  const linha = linhas.findLast((l) => l[campo] !== null)
  return linha ? { ano: linha.ano, valor: linha[campo]! } : null
}

export interface LinhaIntegrada {
  letra: string
  setor: string
  saldo12m: number | null
  admissoes12m: number | null
  pessoal: number | null
  partePessoal: number | null
  salario: number | null
  unidades: number | null
  ativas: number | null
  parteAtivas: number | null
  aberturas: number | null
  encerramentos: number | null
  mei: number | null
}

export interface Integrada {
  linhas: LinhaIntegrada[]
  periodos: { caged: string[] | null; cempre: string | null; rfb: string | null }
}

/**
 * Junta as fontes por setor. Cada medida vem de uma fonte e um período só:
 * as fontes nunca são somadas entre si. Setor ausente numa fonte fica null.
 */
export function integrar(caged: Caged[], cempre: Cempre[], rfb: Rfb[]): Integrada {
  const meses = unicos(caged.map((l) => l.competencia))
  const fim = ultimo(meses)
  const janela = fim ? janelaDe12Meses(meses, fim) : null
  const ano = ultimo(unicos(cempre.map((l) => l.ano))) ?? null
  const mesRfb = ultimo(unicos(rfb.map((l) => l.competencia))) ?? null

  const saldos = new Map(
    cagedPorSetor(janela ? caged.filter((l) => janela.includes(l.competencia)) : []).map((l) => [
      l.letra,
      l,
    ]),
  )
  const doAno = cempre.filter((l) => l.ano === ano)
  const doMes = rfb.filter((l) => l.competencia === mesRfb)
  const totalPessoal = doTotal(doAno)[0]?.pessoal_ocupado ?? null
  const totalAtivas = doTotal(doMes)[0]?.ativas ?? null

  const linhas = Object.keys(SETORES).map((letra) => {
    const c = saldos.get(letra)
    const e = doAno.find((l) => letraDoSetor(l.setor) === letra)
    const r = doMes.find((l) => letraDoSetor(l.setor) === letra)
    return {
      letra,
      setor: SETORES[letra]!,
      saldo12m: c?.saldo ?? null,
      admissoes12m: c?.admissoes ?? null,
      pessoal: e?.pessoal_ocupado ?? null,
      partePessoal: parte(e?.pessoal_ocupado ?? null, totalPessoal),
      salario: e ? salarioReal(e) : null,
      unidades: e?.unidades_locais ?? null,
      ativas: r?.ativas ?? null,
      parteAtivas: parte(r?.ativas ?? null, totalAtivas),
      aberturas: r?.aberturas ?? null,
      encerramentos: r?.encerramentos ?? null,
      mei: r?.ativas_mei ?? null,
    }
  })
  return { linhas, periodos: { caged: janela, cempre: ano, rfb: mesRfb } }
}

export function maior<T>(linhas: T[], valor: (linha: T) => number | null): T | undefined {
  return linhas
    .filter((l) => valor(l) !== null)
    .sort((a, b) => valor(b)! - valor(a)!)[0]
}

/** Saldo do CAGED por ano civil, só de anos com os 12 meses. */
export function saldoPorAnoCompleto(serie: CagedMes[]): { ano: string; saldo: number }[] {
  return unicos(serie.map((m) => m.competencia.slice(0, 4)))
    .map((ano) => ({ ano, meses: serie.filter((m) => m.competencia.startsWith(ano)) }))
    .filter(({ meses }) => meses.length === 12)
    .map(({ ano, meses }) => ({ ano, saldo: somar(meses).saldo }))
}
