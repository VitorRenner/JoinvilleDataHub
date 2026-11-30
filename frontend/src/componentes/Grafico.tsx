import { lazy, Suspense } from 'react'
import type { Formatar } from '../dominio/formato'

export interface Serie {
  chave: string
  nome: string
  cor?: 1 | 2 | 3
  tipo?: 'linha' | 'coluna'
}

/** Um eixo só por gráfico: medidas de escalas diferentes ficam em gráficos separados. */
export interface PropsGrafico {
  dados: object[]
  x: string
  formatarX?: (valor: string) => string
  series: Serie[]
  formatar: Formatar
  descricao: string
}

// A biblioteca de gráficos é o maior arquivo: os números aparecem antes dela
const Graficos = lazy(() => import('./Graficos'))

export function Grafico(props: PropsGrafico) {
  return (
    <Suspense fallback={<div className="grafico" role="status" aria-label="Carregando gráfico" />}>
      <Graficos {...props} />
    </Suspense>
  )
}
