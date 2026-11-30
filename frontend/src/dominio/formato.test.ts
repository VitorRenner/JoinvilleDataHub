import { describe, expect, it } from 'vitest'
import { paraCsv } from './csv'
import { bilhoes, comSinal, numero, periodo, porcento, SEM_DADO } from './formato'

describe('formato', () => {
  it('usa o padrão brasileiro', () => {
    expect(numero(311144)).toBe('311.144')
    expect(porcento(12.34)).toBe('12,3%')
    expect(comSinal(132)).toBe('+132')
    expect(comSinal(-201)).toBe('-201')
    expect(bilhoes(45_000_000_000)).toBe('R$ 45 bi')
  })
  it('ausente nunca vira zero', () => {
    expect(numero(null)).toBe(SEM_DADO)
    expect(numero(undefined)).toBe(SEM_DADO)
    expect(numero(0)).toBe('0')
    expect(porcento(0.01)).toBe('menos de 0,1%')
    expect(porcento(0)).toBe('0%')
  })
  it('formata períodos', () => {
    expect(periodo('2026-09')).toBe('set/2026')
    expect(periodo('2024')).toBe('2024')
    expect(periodo(null)).toBe(SEM_DADO)
  })
})

describe('csv', () => {
  it('separa, escapa e deixa vazio o que não existe', () => {
    expect(paraCsv(['a', 'b'], [['x;"y"', 1.5], ['z', null]])).toBe(
      '\uFEFFa;b\r\n"x;""y""";1,5\r\nz;',
    )
  })
})
