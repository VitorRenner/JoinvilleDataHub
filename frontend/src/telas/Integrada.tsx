import { useMemo } from 'react'
import { Link } from 'react-router'
import type { Caged, Cempre, Ibge, Rfb } from '../api/tipos'
import { useDados } from '../api/useDados'
import { Carregando, Com, Erro } from '../componentes/Estado'
import { Grafico } from '../componentes/Grafico'
import { Barras, Cartao, Pagina } from '../componentes/Pecas'
import {
  ibgePorAno,
  integrar,
  maior,
  maisRecente,
  saldoPorAnoCompleto,
  ultimo,
  type LinhaIntegrada,
} from '../dominio/calculos'
import { bilhoes, comSinal, dinheiro, numero, periodo, porcento } from '../dominio/formato'

export default function TelaIntegrada() {
  const caged = useDados('caged')
  const cempre = useDados('cempre')
  const rfb = useDados('rfb')
  const serie = useDados('cagedSerie')
  const ibge = useDados('ibge')

  const doSetor = [
    { nome: 'CAGED', ...caged },
    { nome: 'CEMPRE', ...cempre },
    { nome: 'Receita Federal', ...rfb },
  ]
  const comErro = doSetor.filter((f) => f.erro)
  const carregando = doSetor.some((f) => !f.dados && !f.erro)

  return (
    <Pagina
      titulo="Análise integrada"
      resumo="As quatro APIs juntas, pelo setor econômico e no município. Cada medida mantém sua fonte e seu período; fontes diferentes nunca são somadas."
    >
      {comErro.map((f) => (
        <Erro key={f.nome} mensagem={`${f.nome}: ${f.erro}`} tentarDeNovo={f.tentarDeNovo} />
      ))}
      {carregando ? (
        <Carregando />
      ) : (
        <PorSetor caged={caged.dados} cempre={cempre.dados} rfb={rfb.dados} />
      )}
      <div className="grade">
        <Com estado={serie} nome="CAGED">
          {(dados) => {
            const anos = saldoPorAnoCompleto(dados)
            return (
              <Cartao
                titulo="Município: saldo de empregos por ano"
                fonte="Novo CAGED, só anos com os 12 meses"
                arquivo="municipio-saldo"
                linhas={anos}
                colunas={[
                  { titulo: 'Ano', valor: (l) => l.ano },
                  { titulo: 'Saldo', valor: (l) => l.saldo, formatar: comSinal },
                ]}
              >
                <Grafico
                  dados={anos}
                  x="ano"
                  series={[{ chave: 'saldo', nome: 'Saldo', tipo: 'coluna' }]}
                  formatar={comSinal}
                  descricao="Saldo de empregos por ano completo"
                />
              </Cartao>
            )
          }}
        </Com>
        <Com estado={ibge} nome="IBGE">
          {(dados) => <PibEPopulacao dados={dados} />}
        </Com>
      </div>
    </Pagina>
  )
}

function PibEPopulacao({ dados }: { dados: Ibge[] }) {
  const linhas = ibgePorAno(dados)
  const ate = maisRecente(linhas, 'pib')?.ano
  const recorte = linhas.filter((l) => l.ano >= '2010')
  return (
    <Cartao
      titulo="Município: PIB por ano"
      fonte={`IBGE (SIDRA), até ${ate ?? 'sem dado'}`}
      nota="Preços correntes, sem correção pela inflação. A tabela inclui a população."
      arquivo="municipio-pib"
      linhas={recorte}
      colunas={[
        { titulo: 'Ano', valor: (l) => l.ano },
        { titulo: 'PIB (R$)', valor: (l) => l.pib, formatar: numero },
        { titulo: 'População', valor: (l) => l.populacao, formatar: numero },
      ]}
    >
      <Grafico
        dados={recorte.filter((l) => ate && l.ano <= ate)}
        x="ano"
        series={[{ chave: 'pib', nome: 'PIB' }]}
        formatar={bilhoes}
        descricao="PIB de Joinville por ano"
      />
    </Cartao>
  )
}

/** undefined = a fonte não carregou, diferente de não ter dado: o cartão dela some. */
function PorSetor({ caged, cempre, rfb }: { caged?: Caged[]; cempre?: Cempre[]; rfb?: Rfb[] }) {
  const { linhas, periodos } = useMemo(
    () => integrar(caged ?? [], cempre ?? [], rfb ?? []),
    [caged, cempre, rfb],
  )
  if (!caged && !cempre && !rfb) return null
  const fonteCaged = periodos.caged
    ? `Novo CAGED, ${periodo(periodos.caged[0])} a ${periodo(ultimo(periodos.caged))}`
    : 'Novo CAGED: sem 12 meses seguidos'
  const fonteCempre = `CEMPRE, IBGE, ${periodo(periodos.cempre)}`
  const fonteRfb = `Receita Federal, ${periodo(periodos.rfb)}`

  const barras = (valor: (l: LinhaIntegrada) => number | null) =>
    linhas.map((l) => ({ chave: l.letra, nome: l.setor, valor: valor(l) }))

  const maisPessoas = maior(linhas, (l) => l.pessoal)
  const maisEmpresas = maior(linhas, (l) => l.ativas)
  const maisVagas = maior(linhas, (l) => l.saldo12m)
  const menosVagas = maior(linhas, (l) => (l.saldo12m === null ? null : -l.saldo12m))
  const maisSalario = maior(linhas, (l) => l.salario)

  return (
    <>
      <section className="leituras" aria-label="Principais leituras">
        <h2>Principais leituras</h2>
        <ul>
          {maisPessoas && (
            <li>
              <Setor linha={maisPessoas} /> reúne mais gente ocupada: {numero(maisPessoas.pessoal)}{' '}
              pessoas, {porcento(maisPessoas.partePessoal)} do total. <small>{fonteCempre}</small>
            </li>
          )}
          {maisEmpresas && (
            <li>
              <Setor linha={maisEmpresas} /> tem mais empresas ativas:{' '}
              {numero(maisEmpresas.ativas)}, {porcento(maisEmpresas.parteAtivas)} do total.{' '}
              <small>{fonteRfb}</small>
            </li>
          )}
          {maisVagas && menosVagas && (
            <li>
              Em 12 meses, o melhor saldo de empregos foi de <Setor linha={maisVagas} /> (
              {comSinal(maisVagas.saldo12m)}) e o pior, de <Setor linha={menosVagas} /> (
              {comSinal(menosVagas.saldo12m)}). <small>{fonteCaged}</small>
            </li>
          )}
          {maisSalario && (
            <li>
              O maior salário médio é de <Setor linha={maisSalario} />:{' '}
              {dinheiro(maisSalario.salario)} por mês. <small>{fonteCempre}</small>
            </li>
          )}
        </ul>
      </section>
      <div className="grade">
        {caged && (
          <Cartao
            titulo="Saldo de empregos em 12 meses"
            fonte={fonteCaged}
            arquivo="integrada-saldo"
            linhas={linhas}
            colunas={[
              { titulo: 'Setor', valor: (l) => l.setor },
              { titulo: 'Saldo', valor: (l) => l.saldo12m, formatar: comSinal },
            ]}
          >
            <Barras divergente formatar={comSinal} barras={barras((l) => l.saldo12m)} />
          </Cartao>
        )}
        {cempre && (
          <Cartao
            titulo="Parte do pessoal ocupado"
            fonte={fonteCempre}
            arquivo="integrada-pessoal"
            linhas={linhas}
            colunas={[
              { titulo: 'Setor', valor: (l) => l.setor },
              { titulo: '% do total', valor: (l) => l.partePessoal, formatar: porcento },
            ]}
          >
            <Barras formatar={porcento} barras={barras((l) => l.partePessoal)} />
          </Cartao>
        )}
        {rfb && (
          <Cartao
            titulo="Parte das empresas ativas"
            fonte={fonteRfb}
            nota="Inclui MEI, por isso não se compara com as unidades locais do CEMPRE."
            arquivo="integrada-ativas"
            linhas={linhas}
            colunas={[
              { titulo: 'Setor', valor: (l) => l.setor },
              { titulo: '% do total', valor: (l) => l.parteAtivas, formatar: porcento },
            ]}
          >
            <Barras formatar={porcento} barras={barras((l) => l.parteAtivas)} />
          </Cartao>
        )}
        {cempre && (
          <Cartao
            titulo="Salário médio mensal"
            fonte={fonteCempre}
            arquivo="integrada-salario"
            linhas={linhas}
            colunas={[
              { titulo: 'Setor', valor: (l) => l.setor },
              { titulo: 'Salário', valor: (l) => l.salario, formatar: dinheiro },
            ]}
          >
            <Barras formatar={dinheiro} barras={barras((l) => l.salario)} />
          </Cartao>
        )}
        <Cartao
          titulo="Todas as fontes por setor"
          fonte={[
            caged ? fonteCaged : 'CAGED não carregou',
            cempre ? fonteCempre : 'CEMPRE não carregou',
            rfb ? fonteRfb : 'Receita Federal não carregou',
          ].join(' · ')}
          arquivo="integrada-setores"
          largo
          linhas={linhas}
          colunas={[
            { titulo: 'Setor', valor: (l) => l.setor },
            { titulo: 'Saldo 12 meses', valor: (l) => l.saldo12m, formatar: comSinal },
            { titulo: 'Admissões 12 meses', valor: (l) => l.admissoes12m, formatar: numero },
            { titulo: 'Pessoal ocupado', valor: (l) => l.pessoal, formatar: numero },
            { titulo: 'Salário médio', valor: (l) => l.salario, formatar: dinheiro },
            { titulo: 'Unidades locais', valor: (l) => l.unidades, formatar: numero },
            { titulo: 'Empresas ativas', valor: (l) => l.ativas, formatar: numero },
            { titulo: 'MEI', valor: (l) => l.mei, formatar: numero },
            { titulo: 'Aberturas', valor: (l) => l.aberturas, formatar: numero },
            { titulo: 'Encerramentos', valor: (l) => l.encerramentos, formatar: numero },
          ]}
        />
      </div>
    </>
  )
}

function Setor({ linha }: { linha: LinhaIntegrada }) {
  return <Link to={`/area?setor=${linha.letra}`}>{linha.setor}</Link>
}
