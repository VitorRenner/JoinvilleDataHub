import { useSearchParams } from 'react-router'
import type { Caged, Cempre, Rfb } from '../api/tipos'
import { useDados } from '../api/useDados'
import { Com } from '../componentes/Estado'
import { Grafico } from '../componentes/Grafico'
import { Cartao, Escolha, Indicador, Pagina } from '../componentes/Pecas'
import { janelaDe12Meses, salarioReal, somar, ultimo, unicos } from '../dominio/calculos'
import { comSinal, dinheiro, numero, periodo } from '../dominio/formato'
import { SETORES, letraDoSetor } from '../dominio/setores'

export default function TelaPorArea() {
  const [parametros, setParametros] = useSearchParams()
  const pedido = parametros.get('setor') ?? 'C'
  const letra = Object.hasOwn(SETORES, pedido) ? pedido : 'C'
  const caged = useDados('caged')
  const cempre = useDados('cempre')
  const rfb = useDados('rfb')

  return (
    <Pagina
      titulo="Por área econômica"
      resumo="Um setor visto pelas três fontes que o detalham. O IBGE publica só o total do município; bairro ainda não existe nas APIs."
    >
      <div className="filtros">
        <Escolha
          rotulo="Setor"
          valor={letra}
          opcoes={Object.entries(SETORES).map(([valor, nome]) => ({ valor, nome }))}
          aoMudar={(setor) => setParametros({ setor })}
        />
      </div>
      <Com estado={caged} nome="CAGED">
        {(dados) => <ParteCaged dados={dados} letra={letra} />}
      </Com>
      <Com estado={cempre} nome="CEMPRE">
        {(dados) => <ParteCempre dados={dados} letra={letra} />}
      </Com>
      <Com estado={rfb} nome="Receita Federal">
        {(dados) => <ParteRfb dados={dados} letra={letra} />}
      </Com>
    </Pagina>
  )
}

const doSetor = <T extends { setor: string }>(dados: T[], letra: string) =>
  dados.filter((l) => letraDoSetor(l.setor) === letra)

function Vazio({ fonte }: { fonte: string }) {
  return <p className="estado">{fonte}: sem dado para este setor.</p>
}

function ParteCaged({ dados, letra }: { dados: Caged[]; letra: string }) {
  const serie = doSetor(dados, letra)
  const meses = unicos(dados.map((l) => l.competencia))
  const janela = janelaDe12Meses(meses, ultimo(meses)!)
  if (serie.length === 0) return <Vazio fonte="CAGED" />

  const recentes = janela ? serie.filter((l) => janela.includes(l.competencia)) : []
  const soma = recentes.length > 0 ? somar(recentes) : null
  const fonte = janela
    ? `Novo CAGED, ${periodo(janela[0])} a ${periodo(ultimo(janela))}`
    : 'Novo CAGED: sem 12 meses seguidos'

  return (
    <section className="bloco">
      <h2>Emprego formal</h2>
      <div className="indicadores">
        <Indicador rotulo="Saldo em 12 meses" valor={comSinal(soma?.saldo)} fonte={fonte} />
        <Indicador rotulo="Admissões em 12 meses" valor={numero(soma?.admissoes)} fonte={fonte} />
        <Indicador rotulo="Demissões em 12 meses" valor={numero(soma?.demissoes)} fonte={fonte} />
      </div>
      <Cartao
        titulo={`Saldo mensal: ${SETORES[letra]}`}
        fonte={`Novo CAGED, ${periodo(serie[0]!.competencia)} a ${periodo(ultimo(serie)!.competencia)}`}
        nota="Meses sem movimentação registrada no setor não aparecem."
        arquivo={`area-${letra}-caged`}
        linhas={serie}
        colunas={[
          { titulo: 'Mês', valor: (l) => l.competencia },
          { titulo: 'Admissões', valor: (l) => l.admissoes, formatar: numero },
          { titulo: 'Demissões', valor: (l) => l.demissoes, formatar: numero },
          { titulo: 'Saldo', valor: (l) => l.saldo, formatar: comSinal },
        ]}
      >
        <Grafico
          dados={serie}
          x="competencia"
          formatarX={periodo}
          series={[{ chave: 'saldo', nome: 'Saldo', tipo: 'coluna' }]}
          formatar={comSinal}
          descricao={`Saldo mensal de empregos em ${SETORES[letra]}`}
        />
      </Cartao>
    </section>
  )
}

function ParteCempre({ dados, letra }: { dados: Cempre[]; letra: string }) {
  const linhas = doSetor(dados, letra).sort((a, b) => a.ano.localeCompare(b.ano))
  const atual = ultimo(linhas)
  if (!atual) return <Vazio fonte="CEMPRE" />
  const fonte = `CEMPRE, IBGE, ${atual.ano}`

  return (
    <section className="bloco">
      <h2>Estrutura e salário</h2>
      <div className="indicadores">
        <Indicador rotulo="Pessoal ocupado" valor={numero(atual.pessoal_ocupado)} fonte={fonte} />
        <Indicador rotulo="Unidades locais" valor={numero(atual.unidades_locais)} fonte={fonte} />
        <Indicador
          rotulo="Salário médio mensal"
          valor={dinheiro(salarioReal(atual))}
          fonte={fonte}
        />
      </div>
      <Cartao
        titulo={`Evolução: ${SETORES[letra]}`}
        fonte="CEMPRE, IBGE"
        nota="Salário sem correção pela inflação."
        arquivo={`area-${letra}-cempre`}
        linhas={linhas}
        colunas={[
          { titulo: 'Ano', valor: (l) => l.ano },
          { titulo: 'Pessoal ocupado', valor: (l) => l.pessoal_ocupado, formatar: numero },
          { titulo: 'Unidades locais', valor: (l) => l.unidades_locais, formatar: numero },
          { titulo: 'Salário médio', valor: salarioReal, formatar: dinheiro },
        ]}
      />
    </section>
  )
}

function ParteRfb({ dados, letra }: { dados: Rfb[]; letra: string }) {
  const linhas = doSetor(dados, letra).sort((a, b) => a.competencia.localeCompare(b.competencia))
  const atual = ultimo(linhas)
  if (!atual) return <Vazio fonte="Receita Federal" />
  const fonte = `Receita Federal, ${periodo(atual.competencia)}`

  return (
    <section className="bloco">
      <h2>Empresas</h2>
      <div className="indicadores">
        <Indicador rotulo="Empresas ativas" valor={numero(atual.ativas)} fonte={fonte} />
        <Indicador rotulo="Ativas MEI" valor={numero(atual.ativas_mei)} fonte={fonte} />
        <Indicador rotulo="Ativas no Simples" valor={numero(atual.ativas_simples)} fonte={fonte} />
      </div>
      <Cartao
        titulo={`Por mês: ${SETORES[letra]}`}
        fonte="Cadastro CNPJ, Receita Federal"
        arquivo={`area-${letra}-rfb`}
        linhas={linhas}
        colunas={[
          { titulo: 'Mês', valor: (l) => l.competencia },
          { titulo: 'Ativas', valor: (l) => l.ativas, formatar: numero },
          { titulo: 'Aberturas', valor: (l) => l.aberturas, formatar: numero },
          { titulo: 'Encerramentos', valor: (l) => l.encerramentos, formatar: numero },
          { titulo: 'MEI', valor: (l) => l.ativas_mei, formatar: numero },
          { titulo: 'Simples', valor: (l) => l.ativas_simples, formatar: numero },
        ]}
      />
    </section>
  )
}
