import { describe, expect, it } from 'vitest'
import type { Caged, Cempre, Ibge, Rfb } from '../api/tipos'
import {
  acumular,
  cagedPorSetor,
  ibgePorAno,
  integrar,
  janelaDe12Meses,
  maisRecente,
  salarioReal,
  saldoPorAnoCompleto,
  variacao,
} from './calculos'
import { letraDoSetor, nomeDoSetor } from './setores'

const mes = (competencia: string, saldo: number, setor = 'C'): Caged => ({
  competencia,
  setor,
  admissoes: saldo > 0 ? saldo : 0,
  demissoes: saldo < 0 ? -saldo : 0,
  saldo,
})
const ano = (a: string, saldo = 1, setor = 'C') =>
  Array.from({ length: 12 }, (_, i) => mes(`${a}-${String(i + 1).padStart(2, '0')}`, saldo, setor))
const cempre = (setor: string, pessoal: number | null, salario: number | null): Cempre => ({
  ano: '2024',
  setor,
  unidades_locais: 1,
  pessoal_ocupado: pessoal,
  salario_medio: salario,
})
const rfb = (setor: string, ativas: number): Rfb => ({
  competencia: '2026-11',
  setor,
  ativas,
  aberturas: 1,
  encerramentos: 1,
  ativas_mei: 1,
  ativas_simples: 1,
})
const ibge = (a: string, indicador: string, valor: number): Ibge => ({
  ano: a,
  indicador,
  descricao: '',
  valor,
  unidade: '',
})

describe('setores', () => {
  it('reconhece letra sozinha e letra com nome', () => {
    expect(letraDoSetor('C')).toBe('C')
    expect(letraDoSetor('C Indústrias de transformação')).toBe('C')
  })
  it('não confunde Total com a seção T', () => {
    expect(letraDoSetor('Total')).toBeNull()
    expect(nomeDoSetor('Total')).toBe('Total')
    expect(nomeDoSetor('T')).toBe('Serviços domésticos')
  })
})

describe('caged', () => {
  it('monta a janela de 12 meses virando o ano', () => {
    const meses = [...ano('2025'), ...ano('2026')].map((m) => m.competencia)
    const janela = janelaDe12Meses(meses, '2026-09')!
    expect(janela[0]).toBe('2025-10')
    expect(janela).toHaveLength(12)
    expect(janela[11]).toBe('2026-09')
  })
  it('não soma 12 meses se faltar algum', () => {
    const meses = ano('2025').map((m) => m.competencia).filter((m) => m !== '2025-05')
    expect(janelaDe12Meses(meses, '2025-12')).toBeNull()
  })
  it('acumula o saldo', () => {
    const serie = acumular([mes('2026-01', 5), mes('2026-02', -8)])
    expect(serie.map((m) => m.acumulado)).toEqual([5, -3])
  })
  it('soma por setor e ignora o que não é setor', () => {
    const linhas = [mes('2026-01', 5), mes('2026-02', 2), mes('2026-01', 9, 'Total')]
    expect(cagedPorSetor(linhas)).toMatchObject([{ letra: 'C', saldo: 7 }])
  })
  it('só mostra anos completos', () => {
    const serie = [...ano('2025', 2), mes('2026-01', 9)]
    expect(saldoPorAnoCompleto(serie)).toEqual([{ ano: '2025', saldo: 24 }])
  })
})

describe('ausência de dado', () => {
  it('variação sem base é null', () => {
    expect(variacao(10, 0)).toBeNull()
    expect(variacao(10, null)).toBeNull()
    expect(variacao(5, -10)).toBe(150)
  })
  it('salário zero sem ninguém ocupado não é salário', () => {
    expect(salarioReal(cempre('T', 0, 0))).toBeNull()
    expect(salarioReal(cempre('C', 10, 4000))).toBe(4000)
  })
  it('ano sem publicação do IBGE vira null, não zero', () => {
    const linhas = ibgePorAno([
      ibge('2021', 'populacao_estimada', 100),
      ibge('2021', 'pib', 50),
      ibge('2023', 'pib', 80),
    ])
    expect(linhas.map((l) => l.ano)).toEqual(['2021', '2022', '2023'])
    expect(linhas[0]!.pibPorHabitante).toBe(500)
    expect(linhas[1]).toMatchObject({ populacao: null, pib: null })
    expect(linhas[2]!.pibPorHabitante).toBeNull()
    expect(maisRecente(linhas, 'populacao')).toEqual({ ano: '2021', valor: 100 })
  })
  it('IBGE vazio não quebra', () => {
    expect(ibgePorAno([])).toEqual([])
    expect(maisRecente([], 'pib')).toBeNull()
  })
})

describe('integração', () => {
  it('junta pela letra e usa o total oficial nas participações', () => {
    const { linhas, periodos } = integrar(
      ano('2025', 3),
      [cempre('C Indústrias', 40, 4000), cempre('Total', 100, 3000)],
      [rfb('C Indústrias', 30), rfb('Total', 120)],
    )
    expect(linhas.find((l) => l.letra === 'C')).toMatchObject({
      saldo12m: 36,
      pessoal: 40,
      partePessoal: 40,
      ativas: 30,
      parteAtivas: 25,
    })
    expect(periodos).toMatchObject({ cempre: '2024', rfb: '2026-11' })
  })
  it('setor ausente numa fonte fica sem dado', () => {
    const { linhas } = integrar(ano('2025'), [], [])
    expect(linhas.find((l) => l.letra === 'U')).toMatchObject({
      saldo12m: null,
      pessoal: null,
      ativas: null,
    })
  })
  it('sem 12 meses de CAGED, não inventa saldo', () => {
    const { linhas, periodos } = integrar([mes('2026-01', 5)], [], [])
    expect(linhas.every((l) => l.saldo12m === null)).toBe(true)
    expect(periodos.caged).toBeNull()
  })
})
