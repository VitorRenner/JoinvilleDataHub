import { useState } from 'react'
import type { Cempre } from '../api/tipos'
import { useDados } from '../api/useDados'
import { Com } from '../componentes/Estado'
import { Grafico } from '../componentes/Grafico'
import { Barras, Cartao, Delta, Escolha, Indicador, Pagina } from '../componentes/Pecas'
import { dosSetores, doTotal, salarioReal, ultimo, unicos, variacao } from '../dominio/calculos'
import { dinheiro, numero, type Formatar } from '../dominio/formato'
import { nomeDoSetor } from '../dominio/setores'

const FONTE = 'CEMPRE, IBGE'

const MEDIDAS: Record<string, { nome: string; valor: (l: Cempre) => number | null; formatar: Formatar }> = {
  pessoal: { nome: 'Pessoal ocupado', valor: (l) => l.pessoal_ocupado, formatar: numero },
  unidades: { nome: 'Unidades locais', valor: (l) => l.unidades_locais, formatar: numero },
  salario: { nome: 'Salário médio mensal', valor: salarioReal, formatar: dinheiro },
}

export default function TelaCempre() {
  const cempre = useDados('cempre')
  return (
    <Pagina
      titulo="Empresas e salários (CEMPRE)"
      resumo="Unidades locais, pessoal ocupado e salário médio mensal por setor, uma vez por ano."
    >
      <Com estado={cempre} nome="CEMPRE">
        {(dados) => <Conteudo dados={dados} />}
      </Com>
    </Pagina>
  )
}

function Conteudo({ dados }: { dados: Cempre[] }) {
  const anos = unicos(dados.map((l) => l.ano))
  const [ano, setAno] = useState(ultimo(anos)!)
  const [medida, setMedida] = useState('pessoal')
  const m = MEDIDAS[medida]!

  const totais = doTotal(dados).sort((a, b) => a.ano.localeCompare(b.ano))
  const total = totais.find((l) => l.ano === ano)
  const anterior = totais.filter((l) => l.ano < ano).at(-1)
  const setores = dosSetores(dados.filter((l) => l.ano === ano))
  const fonte = `${FONTE}, ${ano}`

  return (
    <>
      <div className="filtros">
        <Escolha
          rotulo="Ano"
          valor={ano}
          opcoes={anos.map((a) => ({ valor: a, nome: a }))}
          aoMudar={setAno}
        />
        <Escolha
          rotulo="Medida"
          valor={medida}
          opcoes={Object.entries(MEDIDAS).map(([valor, { nome }]) => ({ valor, nome }))}
          aoMudar={setMedida}
        />
      </div>
      <div className="indicadores">
        {Object.values(MEDIDAS).map(({ nome, valor, formatar }) => (
          <Indicador
            key={nome}
            rotulo={nome}
            valor={formatar(total ? valor(total) : null)}
            fonte={`${fonte}, total oficial`}
            nota={
              anterior && (
                <Delta
                  tipo="porcento"
                  valor={variacao(total ? valor(total) : null, valor(anterior))}
                  contra={`contra ${anterior.ano}`}
                />
              )
            }
          />
        ))}
      </div>
      <div className="grade">
        <Cartao
          titulo={`${m.nome} por setor`}
          fonte={fonte}
          nota="Valores não divulgados pelo IBGE aparecem como sem dado."
          arquivo={`cempre-${medida}-${ano}`}
          largo
          linhas={setores}
          colunas={[
            { titulo: 'Setor', valor: (l) => nomeDoSetor(l.setor) },
            ...Object.values(MEDIDAS).map(({ nome, valor, formatar }) => ({
              titulo: nome,
              valor,
              formatar,
            })),
          ]}
        >
          <Barras
            formatar={m.formatar}
            barras={setores.map((l) => ({
              chave: l.setor,
              nome: nomeDoSetor(l.setor),
              valor: m.valor(l),
            }))}
          />
        </Cartao>
        <Cartao
          titulo={`${m.nome}: total do município`}
          fonte={`${FONTE}, ${anos[0]} a ${ultimo(anos)}`}
          nota="Salário sem correção pela inflação."
          arquivo={`cempre-${medida}-total`}
          largo
          linhas={totais}
          colunas={[
            { titulo: 'Ano', valor: (l) => l.ano },
            { titulo: m.nome, valor: m.valor, formatar: m.formatar },
          ]}
        >
          <Grafico
            dados={totais.map((l) => ({ ano: l.ano, valor: m.valor(l) }))}
            x="ano"
            series={[{ chave: 'valor', nome: m.nome, tipo: 'coluna' }]}
            formatar={m.formatar}
            descricao={`${m.nome} por ano, total de Joinville`}
          />
        </Cartao>
      </div>
    </>
  )
}
