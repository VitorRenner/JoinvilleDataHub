import type { Ibge } from '../api/tipos'
import { useDados } from '../api/useDados'
import { Com } from '../componentes/Estado'
import { Grafico } from '../componentes/Grafico'
import { Cartao, Indicador, Pagina } from '../componentes/Pecas'
import { ibgePorAno, maisRecente, type LinhaIbge } from '../dominio/calculos'
import { bilhoes, decimal, dinheiroInteiro, numero, porcento, type Formatar } from '../dominio/formato'

const MEDIDAS: {
  campo: Exclude<keyof LinhaIbge, 'ano'>
  nome: string
  formatar: Formatar
  nota?: string
}[] = [
  { campo: 'populacao', nome: 'População estimada', formatar: numero },
  {
    campo: 'pib',
    nome: 'PIB a preços correntes',
    formatar: bilhoes,
    nota: 'Sem correção pela inflação.',
  },
  { campo: 'participacao', nome: 'Participação no PIB de SC', formatar: porcento },
  {
    campo: 'pibPorHabitante',
    nome: 'PIB por habitante',
    formatar: dinheiroInteiro,
    nota: 'Calculado só nos anos em que o IBGE publicou os dois dados. Sem correção pela inflação.',
  },
]

export default function TelaIbge() {
  const ibge = useDados('ibge')
  return (
    <Pagina
      titulo="População e PIB (IBGE)"
      resumo="Séries anuais de Joinville. Anos sem publicação ficam em branco no gráfico."
    >
      <Com estado={ibge} nome="IBGE">
        {(dados) => <Conteudo dados={dados} />}
      </Com>
    </Pagina>
  )
}

function Conteudo({ dados }: { dados: Ibge[] }) {
  const linhas = ibgePorAno(dados)
  return (
    <>
      <div className="indicadores">
        {MEDIDAS.map(({ campo, nome, formatar }) => {
          const recente = maisRecente(linhas, campo)
          return (
            <Indicador
              key={campo}
              rotulo={nome}
              valor={formatar(recente?.valor)}
              fonte={`IBGE (SIDRA)${recente ? `, ${recente.ano}` : ''}`}
            />
          )
        })}
      </div>
      <div className="grade">
        {MEDIDAS.map(({ campo, nome, formatar, nota }) => {
          const comDado = linhas.filter((l) => l[campo] !== null)
          const inicio = comDado[0]?.ano
          const fim = comDado.at(-1)?.ano
          const recorte = linhas.filter((l) => inicio && fim && l.ano >= inicio && l.ano <= fim)
          return (
            <Cartao
              key={campo}
              titulo={nome}
              fonte={`IBGE (SIDRA), ${inicio} a ${fim}`}
              nota={nota}
              arquivo={`ibge-${campo}`}
              linhas={recorte}
              colunas={[
                { titulo: 'Ano', valor: (l) => l.ano },
                {
                  titulo: nome,
                  valor: (l) => l[campo],
                  formatar: campo === 'participacao' ? decimal : formatar,
                },
              ]}
            >
              <Grafico
                dados={recorte}
                x="ano"
                series={[{ chave: campo, nome }]}
                formatar={formatar}
                descricao={`${nome} de ${inicio} a ${fim}`}
              />
            </Cartao>
          )
        })}
      </div>
    </>
  )
}
