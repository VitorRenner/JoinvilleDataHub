import { Link } from 'react-router'
import type { CagedMes, Cempre, Ibge, Rfb } from '../api/tipos'
import { useDados } from '../api/useDados'
import { Com } from '../componentes/Estado'
import { Grafico } from '../componentes/Grafico'
import { Cartao, Delta, Indicador, Pagina } from '../componentes/Pecas'
import {
  doTotal,
  ibgePorAno,
  janelaDe12Meses,
  maisRecente,
  somar,
  ultimo,
  unicos,
  variacao,
} from '../dominio/calculos'
import { bilhoes, comSinal, dinheiro, instante, numero, periodo } from '../dominio/formato'
import { situacaoDe } from './situacao'

export default function VisaoGeral() {
  const serie = useDados('cagedSerie')
  const cempre = useDados('cempre')
  const rfb = useDados('rfb')
  const ibge = useDados('ibge')
  const automacoes = useDados('automacoes')

  return (
    <Pagina
      titulo="Visão geral"
      resumo="Os números mais recentes de cada fonte oficial. Cada um mostra o período a que se refere."
    >
      <Com estado={serie} nome="CAGED">
        {(dados) => <ParteCaged serie={dados} />}
      </Com>
      <div className="indicadores">
        <Com estado={rfb} nome="Receita Federal">
          {(dados) => <ParteRfb dados={dados} />}
        </Com>
        <Com estado={cempre} nome="CEMPRE">
          {(dados) => <ParteCempre dados={dados} />}
        </Com>
        <Com estado={ibge} nome="IBGE">
          {(dados) => <ParteIbge dados={dados} />}
        </Com>
      </div>
      <Com estado={serie} nome="CAGED">
        {(dados) => {
          const recorte = dados.slice(-36)
          const fonte = `Novo CAGED, ${periodo(recorte[0]?.competencia)} a ${periodo(ultimo(recorte)?.competencia)}`
          return (
            <Cartao
              titulo="Saldo mensal de empregos"
              fonte={fonte}
              arquivo="visao-geral-saldo"
              linhas={recorte}
              colunas={[
                { titulo: 'Mês', valor: (l) => l.competencia },
                { titulo: 'Saldo', valor: (l) => l.saldo, formatar: comSinal },
              ]}
            >
              <Grafico
                dados={recorte}
                x="competencia"
                formatarX={periodo}
                series={[{ chave: 'saldo', nome: 'Saldo', tipo: 'coluna' }]}
                formatar={comSinal}
                descricao="Saldo mensal de empregos, últimos 36 meses"
              />
            </Cartao>
          )
        }}
      </Com>
      <section className="cartao" aria-label="Atualização dos dados">
        <header>
          <h2>Atualização dos dados</h2>
          <Link to="/automacoes">Ver automações</Link>
        </header>
        <Com estado={automacoes} nome="Automações">
          {(dados) => (
            <ul className="atualizacoes">
              {dados.map((a) => (
                <li key={a.fonte}>
                  <strong>{a.nome}</strong>
                  <span>dados até {periodo(a.ultimo_periodo)}</span>
                  <span>gravados em {instante(a.dados_atualizados_em)}</span>
                  <span>{situacaoDe(a).texto}</span>
                </li>
              ))}
            </ul>
          )}
        </Com>
      </section>
    </Pagina>
  )
}

function ParteCaged({ serie }: { serie: CagedMes[] }) {
  const mes = ultimo(serie)!
  const meses = serie.map((m) => m.competencia)
  const janela = janelaDe12Meses(meses, mes.competencia)
  const ano = janela ? somar(serie.filter((m) => janela.includes(m.competencia))) : null
  const anterior = serie.at(-2)
  const fonte = `Novo CAGED, ${periodo(mes.competencia)}`

  return (
    <div className="indicadores">
      <Indicador
        rotulo="Saldo de empregos no mês"
        valor={comSinal(mes.saldo)}
        fonte={fonte}
        nota={anterior && `${periodo(anterior.competencia)}: ${comSinal(anterior.saldo)}`}
      />
      <Indicador
        rotulo="Saldo em 12 meses"
        valor={comSinal(ano?.saldo)}
        fonte={
          janela
            ? `Novo CAGED, ${periodo(janela[0])} a ${periodo(ultimo(janela))}`
            : 'Novo CAGED: sem 12 meses seguidos'
        }
      />
      <Indicador rotulo="Admissões no mês" valor={numero(mes.admissoes)} fonte={fonte} />
      <Indicador rotulo="Demissões no mês" valor={numero(mes.demissoes)} fonte={fonte} />
    </div>
  )
}

function ParteRfb({ dados }: { dados: Rfb[] }) {
  const meses = unicos(dados.map((l) => l.competencia))
  const [atual, anterior] = [meses.at(-1), meses.at(-2)].map((m) =>
    doTotal(dados).find((l) => l.competencia === m),
  )
  const fonte = `Receita Federal, ${periodo(meses.at(-1))}`
  return (
    <>
      <Indicador
        rotulo="Empresas ativas"
        valor={numero(atual?.ativas)}
        fonte={fonte}
        nota={
          atual && anterior ? (
            <Delta
              valor={atual.ativas - anterior.ativas}
              contra={`contra ${periodo(anterior.competencia)}`}
            />
          ) : undefined
        }
      />
      <Indicador
        rotulo="Aberturas no mês"
        valor={numero(atual?.aberturas)}
        fonte={fonte}
        nota={atual && `${numero(atual.encerramentos)} encerramentos`}
      />
    </>
  )
}

function ParteCempre({ dados }: { dados: Cempre[] }) {
  const totais = doTotal(dados).sort((a, b) => a.ano.localeCompare(b.ano))
  const atual = totais.at(-1)
  const anterior = totais.at(-2)
  const fonte = `CEMPRE, IBGE, ${periodo(atual?.ano)}`
  return (
    <>
      <Indicador
        rotulo="Pessoal ocupado"
        valor={numero(atual?.pessoal_ocupado)}
        fonte={fonte}
        nota={
          atual && anterior ? (
            <Delta
              tipo="porcento"
              valor={variacao(atual.pessoal_ocupado, anterior.pessoal_ocupado)}
              contra={`contra ${anterior.ano}`}
            />
          ) : undefined
        }
      />
      <Indicador
        rotulo="Salário médio mensal"
        valor={dinheiro(atual?.salario_medio)}
        fonte={fonte}
      />
    </>
  )
}

function ParteIbge({ dados }: { dados: Ibge[] }) {
  const linhas = ibgePorAno(dados)
  const populacao = maisRecente(linhas, 'populacao')
  const pib = maisRecente(linhas, 'pib')
  return (
    <>
      <Indicador
        rotulo="População estimada"
        valor={numero(populacao?.valor)}
        fonte={`IBGE, ${periodo(populacao?.ano)}`}
      />
      <Indicador
        rotulo="PIB a preços correntes"
        valor={bilhoes(pib?.valor)}
        fonte={`IBGE, ${periodo(pib?.ano)}`}
      />
    </>
  )
}
