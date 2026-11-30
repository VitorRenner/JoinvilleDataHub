import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
  type TooltipContentProps,
} from 'recharts'
import { curto, type Formatar } from '../dominio/formato'
import type { PropsGrafico, Serie } from './Grafico'

const cor = (n: number) => `var(--serie-${n})`
const EIXO = { fill: 'var(--texto-fraco)', fontSize: 12 }

export default function Graficos({
  dados,
  x,
  formatarX = (v) => v,
  series,
  formatar,
  descricao,
}: PropsGrafico) {
  const temColuna = series.some((s) => s.tipo === 'coluna')
  // Coluna única: azul para positivo e vermelho para negativo, sempre a partir do zero
  const divergente = series.length === 1 && temColuna
  const linhas = divergente
    ? dados.map((d) => ({
        ...d,
        fill: Number((d as Record<string, unknown>)[series[0]!.chave]) < 0 ? 'var(--negativo)' : cor(1),
      }))
    : dados
  // Com poucos pontos, o marcador mostra cada valor e os anos sem publicação
  const comMarcador = dados.length <= 30

  return (
    <figure className="grafico" aria-label={descricao}>
      <ComposedChart
        data={linhas}
        responsive
        style={{ width: '100%', height: '100%' }}
        margin={{ top: 8, right: 12, bottom: 0, left: 0 }}
      >
        <CartesianGrid vertical={false} stroke="var(--grade)" />
        <XAxis
          dataKey={x}
          tickFormatter={formatarX}
          tick={EIXO}
          tickLine={false}
          axisLine={{ stroke: 'var(--eixo)' }}
          minTickGap={28}
        />
        <YAxis
          width="auto"
          tick={EIXO}
          tickLine={false}
          axisLine={false}
          tickFormatter={(v: number) => curto(v)}
          domain={temColuna ? undefined : ['auto', 'auto']}
        />
        {temColuna && <ReferenceLine y={0} stroke="var(--eixo)" />}
        <Tooltip
          cursor={{ stroke: 'var(--eixo)', fill: 'var(--realce)' }}
          content={(props) => (
            <Dica {...props} series={series} formatar={formatar} formatarX={formatarX} />
          )}
        />
        {series.length > 1 && <Legend wrapperStyle={{ fontSize: 13 }} itemSorter={null} />}
        {series.map((s, i) =>
          s.tipo === 'coluna' ? (
            <Bar
              key={s.chave}
              dataKey={s.chave}
              name={s.nome}
              fill={cor(s.cor ?? i + 1)}
              maxBarSize={24}
              radius={[4, 4, 0, 0]}
              isAnimationActive={false}
            />
          ) : (
            <Line
              key={s.chave}
              dataKey={s.chave}
              name={s.nome}
              stroke={cor(s.cor ?? i + 1)}
              strokeWidth={2}
              dot={
                comMarcador && {
                  r: 4,
                  strokeWidth: 2,
                  stroke: 'var(--superficie)',
                  fill: cor(s.cor ?? i + 1),
                }
              }
              activeDot={{ r: 5 }}
              connectNulls={false}
              isAnimationActive={false}
            />
          ),
        )}
      </ComposedChart>
    </figure>
  )
}

function Dica({
  active,
  payload,
  label,
  series,
  formatar,
  formatarX,
}: TooltipContentProps & {
  series: Serie[]
  formatar: Formatar
  formatarX: (valor: string) => string
}) {
  if (!active || payload.length === 0) return null
  return (
    <div className="dica">
      <strong>{formatarX(String(label))}</strong>
      {series.map((s) => {
        const item = payload.find((p) => p.dataKey === s.chave)
        return (
          <p key={s.chave}>
            {s.nome}: {formatar(item ? (item.value as number | null) : null)}
          </p>
        )
      })}
    </div>
  )
}
