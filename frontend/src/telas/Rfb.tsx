import { useState } from 'react'
import type { Rfb } from '../api/tipos'
import { useDados } from '../api/useDados'
import { Com } from '../componentes/Estado'
import { Barras, Cartao, Delta, Escolha, Indicador, Pagina } from '../componentes/Pecas'
import { dosSetores, doTotal, parte, ultimo, unicos } from '../dominio/calculos'
import { comSinal, numero, periodo, porcento } from '../dominio/formato'
import { letraDoSetor, nomeDoSetor } from '../dominio/setores'

const FONTE = 'Cadastro CNPJ, Receita Federal'

const MEDIDAS = {
  ativas: 'Empresas ativas',
  aberturas: 'Aberturas no mês',
  encerramentos: 'Encerramentos no mês',
  ativas_mei: 'Ativas MEI',
  ativas_simples: 'Ativas no Simples',
} as const
type Medida = keyof typeof MEDIDAS
const CHAVES = Object.keys(MEDIDAS) as Medida[]

export default function TelaRfb() {
  const rfb = useDados('rfb')
  return (
    <Pagina
      titulo="Empresas (Receita Federal)"
      resumo="Empresas ativas, aberturas, encerramentos, MEI e Simples, agregados por setor."
    >
      <Com estado={rfb} nome="Receita Federal">
        {(dados) => <Conteudo dados={dados} />}
      </Com>
    </Pagina>
  )
}

function Conteudo({ dados }: { dados: Rfb[] }) {
  const meses = unicos(dados.map((l) => l.competencia))
  const [mes, setMes] = useState(ultimo(meses)!)
  const [medida, setMedida] = useState<Medida>('ativas')

  const anterior = meses.filter((m) => m < mes).at(-1)
  const total = doTotal(dados).find((l) => l.competencia === mes)
  const totalAnterior = doTotal(dados).find((l) => l.competencia === anterior)
  const setores = dosSetores(dados.filter((l) => l.competencia === mes))
  const comparacao = setores.map((l) => {
    const antes = dados.find(
      (a) => a.competencia === anterior && letraDoSetor(a.setor) === letraDoSetor(l.setor),
    )
    return {
      setor: nomeDoSetor(l.setor),
      atual: l[medida],
      antes: antes?.[medida] ?? null,
      diferenca: antes ? l[medida] - antes[medida] : null,
    }
  })
  const fonte = `${FONTE}, ${periodo(mes)}`

  return (
    <>
      <div className="filtros">
        <Escolha
          rotulo="Mês"
          valor={mes}
          opcoes={meses.map((m) => ({ valor: m, nome: periodo(m) }))}
          aoMudar={setMes}
        />
        <Escolha
          rotulo="Medida"
          valor={medida}
          opcoes={CHAVES.map((valor) => ({ valor, nome: MEDIDAS[valor] }))}
          aoMudar={(v) => setMedida(v as Medida)}
        />
      </div>
      <div className="indicadores">
        {CHAVES.map((chave) => (
          <Indicador
            key={chave}
            rotulo={MEDIDAS[chave]}
            valor={numero(total?.[chave])}
            fonte={`${fonte}, total do município`}
            nota={
              total && totalAnterior ? (
                <Delta
                  valor={total[chave] - totalAnterior[chave]}
                  contra={`contra ${periodo(anterior)}`}
                  neutro={chave === 'encerramentos'}
                />
              ) : undefined
            }
          />
        ))}
        <Indicador
          rotulo="Parte de MEI entre as ativas"
          valor={porcento(total ? parte(total.ativas_mei, total.ativas) : null)}
          fonte={fonte}
        />
      </div>
      <p className="aviso">
        Há {meses.length} {meses.length === 1 ? 'mês carregado' : 'meses carregados'}: dá para
        comparar, não para falar em tendência. As aberturas do mês mais recente costumam vir
        subestimadas.
      </p>
      <div className="grade">
        <Cartao
          titulo={`${MEDIDAS[medida]} por setor`}
          fonte={fonte}
          arquivo={`rfb-${medida}-${mes}`}
          largo
          linhas={setores}
          colunas={[
            { titulo: 'Setor', valor: (l) => nomeDoSetor(l.setor) },
            ...CHAVES.map((chave) => ({
              titulo: MEDIDAS[chave],
              valor: (l: Rfb) => l[chave],
              formatar: numero,
            })),
          ]}
        >
          <Barras
            formatar={numero}
            barras={setores.map((l) => ({
              chave: l.setor,
              nome: nomeDoSetor(l.setor),
              valor: l[medida],
            }))}
          />
        </Cartao>
        {anterior && (
          <Cartao
            titulo={`${MEDIDAS[medida]}: ${periodo(anterior)} e ${periodo(mes)}`}
            fonte={FONTE}
            arquivo={`rfb-${medida}-comparacao`}
            largo
            linhas={comparacao}
            colunas={[
              { titulo: 'Setor', valor: (l) => l.setor },
              { titulo: periodo(anterior), valor: (l) => l.antes, formatar: numero },
              { titulo: periodo(mes), valor: (l) => l.atual, formatar: numero },
              { titulo: 'Diferença', valor: (l) => l.diferenca, formatar: comSinal },
            ]}
          />
        )}
      </div>
    </>
  )
}
