import { useMemo, useState } from 'react'
import type { Caged } from '../api/tipos'
import { useDados } from '../api/useDados'
import { Com } from '../componentes/Estado'
import { Grafico } from '../componentes/Grafico'
import { Barras, Cartao, Escolha, Indicador, Pagina } from '../componentes/Pecas'
import { acumular, cagedPorSetor, entre, somar, ultimo, unicos } from '../dominio/calculos'
import { comSinal, numero, periodo } from '../dominio/formato'
import { SETORES, letraDoSetor } from '../dominio/setores'

const FONTE = 'Novo CAGED, Ministério do Trabalho'

export default function TelaCaged() {
  const caged = useDados('caged')
  return (
    <Pagina
      titulo="Emprego formal (CAGED)"
      resumo="Admissões, demissões e saldo de empregos com carteira em Joinville, mês a mês."
    >
      <Com estado={caged} nome="CAGED">
        {(dados) => <Conteudo dados={dados} />}
      </Com>
    </Pagina>
  )
}

function porMes(linhas: Caged[]) {
  return unicos(linhas.map((l) => l.competencia)).map((competencia) => ({
    competencia,
    ...somar(linhas.filter((l) => l.competencia === competencia)),
  }))
}

function Conteudo({ dados }: { dados: Caged[] }) {
  const meses = useMemo(() => unicos(dados.map((l) => l.competencia)), [dados])
  const primeiro = meses[0]!
  const fimDaSerie = ultimo(meses)!
  const [inicio, setInicio] = useState(meses[Math.max(0, meses.length - 24)]!)
  const [fim, setFim] = useState(fimDaSerie)
  const [setor, setSetor] = useState('')

  const recorte = useMemo(
    () =>
      entre(dados, inicio, fim).filter((l) => setor === '' || letraDoSetor(l.setor) === setor),
    [dados, inicio, fim, setor],
  )
  const serie = useMemo(() => acumular(porMes(recorte)), [recorte])
  const setores = useMemo(() => cagedPorSetor(entre(dados, inicio, fim)), [dados, inicio, fim])

  const total = somar(serie)
  const nomePeriodo = `${periodo(inicio)} a ${periodo(fim)}`
  const fonte = `${FONTE}, ${nomePeriodo}`
  const opcoes = meses.map((m) => ({ valor: m, nome: periodo(m) }))
  const atalho = (quantos: number) => {
    setInicio(meses[Math.max(0, meses.length - quantos)]!)
    setFim(fimDaSerie)
  }

  return (
    <>
      <div className="filtros">
        <Escolha
          rotulo="De"
          valor={inicio}
          opcoes={opcoes.filter((o) => o.valor <= fim)}
          aoMudar={setInicio}
        />
        <Escolha
          rotulo="Até"
          valor={fim}
          opcoes={opcoes.filter((o) => o.valor >= inicio)}
          aoMudar={setFim}
        />
        <Escolha
          rotulo="Setor"
          valor={setor}
          opcoes={[
            { valor: '', nome: 'Todos os setores' },
            ...Object.entries(SETORES).map(([valor, nome]) => ({ valor, nome })),
          ]}
          aoMudar={setSetor}
        />
        <div className="atalhos">
          <button type="button" className="botao-leve" onClick={() => atalho(12)}>
            12 meses
          </button>
          <button type="button" className="botao-leve" onClick={() => atalho(24)}>
            24 meses
          </button>
          <button
            type="button"
            className="botao-leve"
            onClick={() => {
              setInicio(primeiro)
              setFim(fimDaSerie)
            }}
          >
            Tudo
          </button>
        </div>
      </div>

      {serie.length === 0 ? (
        <p className="estado">Sem dado para este setor no período.</p>
      ) : (
        <>
          <div className="indicadores">
            <Indicador rotulo="Saldo de empregos" valor={comSinal(total.saldo)} fonte={fonte} />
            <Indicador rotulo="Admissões" valor={numero(total.admissoes)} fonte={fonte} />
            <Indicador rotulo="Demissões" valor={numero(total.demissoes)} fonte={fonte} />
          </div>
          <div className="grade">
            <Cartao
              titulo="Saldo por mês"
              fonte={fonte}
              arquivo="caged-saldo"
              linhas={serie}
              colunas={[
                { titulo: 'Mês', valor: (l) => l.competencia },
                { titulo: 'Saldo', valor: (l) => l.saldo, formatar: comSinal },
              ]}
            >
              <Grafico
                dados={serie}
                x="competencia"
                formatarX={periodo}
                series={[{ chave: 'saldo', nome: 'Saldo', tipo: 'coluna' }]}
                formatar={comSinal}
                descricao={`Saldo mensal de empregos, ${nomePeriodo}`}
              />
            </Cartao>
            <Cartao
              titulo="Saldo acumulado no período"
              fonte={fonte}
              arquivo="caged-acumulado"
              linhas={serie}
              colunas={[
                { titulo: 'Mês', valor: (l) => l.competencia },
                { titulo: 'Acumulado', valor: (l) => l.acumulado, formatar: comSinal },
              ]}
            >
              <Grafico
                dados={serie}
                x="competencia"
                formatarX={periodo}
                series={[{ chave: 'acumulado', nome: 'Saldo acumulado' }]}
                formatar={comSinal}
                descricao={`Saldo acumulado de empregos, ${nomePeriodo}`}
              />
            </Cartao>
            <Cartao
              titulo="Admissões e demissões"
              fonte={fonte}
              arquivo="caged-admissoes-demissoes"
              largo
              linhas={serie}
              colunas={[
                { titulo: 'Mês', valor: (l) => l.competencia },
                { titulo: 'Admissões', valor: (l) => l.admissoes, formatar: numero },
                { titulo: 'Demissões', valor: (l) => l.demissoes, formatar: numero },
              ]}
            >
              <Grafico
                dados={serie}
                x="competencia"
                formatarX={periodo}
                series={[
                  { chave: 'admissoes', nome: 'Admissões' },
                  { chave: 'demissoes', nome: 'Demissões' },
                ]}
                formatar={numero}
                descricao={`Admissões e demissões por mês, ${nomePeriodo}`}
              />
            </Cartao>
            <Cartao
              titulo="Saldo por setor"
              fonte={fonte}
              nota="Mostra todos os setores no período escolhido."
              arquivo="caged-setores"
              largo
              linhas={setores}
              colunas={[
                { titulo: 'Setor', valor: (l) => SETORES[l.letra]! },
                { titulo: 'Admissões', valor: (l) => l.admissoes, formatar: numero },
                { titulo: 'Demissões', valor: (l) => l.demissoes, formatar: numero },
                { titulo: 'Saldo', valor: (l) => l.saldo, formatar: comSinal },
              ]}
            >
              <Barras
                divergente
                formatar={comSinal}
                barras={setores.map((l) => ({
                  chave: l.letra,
                  nome: SETORES[l.letra]!,
                  valor: l.saldo,
                }))}
              />
            </Cartao>
          </div>
        </>
      )}
    </>
  )
}
