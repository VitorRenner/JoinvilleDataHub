import { useDados } from '../api/useDados'
import { Com } from '../componentes/Estado'
import { Pagina } from '../componentes/Pecas'
import { instante, numero, periodo } from '../dominio/formato'
import { situacaoDe } from './situacao'

export default function TelaAutomacoes() {
  const automacoes = useDados('automacoes')
  return (
    <Pagina
      titulo="Automações"
      resumo="Atualizações automáticas de cada fonte, no horário de Brasília. Só rodam com o processo do scheduler ligado no servidor."
    >
      <Com estado={automacoes} nome="Automações">
        {(dados) => (
          <div className="grade">
            {dados.map((a) => {
              const situacao = situacaoDe(a)
              const ultima = a.ultima_execucao
              return (
                <section className="cartao" key={a.fonte} aria-label={a.nome}>
                  <header>
                    <h2>{a.nome}</h2>
                    <span className={`selo ${situacao.classe}`}>{situacao.texto}</span>
                  </header>
                  <dl>
                    <dt>Agenda</dt>
                    <dd>{a.agenda}</dd>
                    <dt>Próxima prevista</dt>
                    <dd>{instante(a.proxima_execucao)}</dd>
                    <dt>Dados até</dt>
                    <dd>{periodo(a.ultimo_periodo)}</dd>
                    <dt>Última gravação</dt>
                    <dd>{instante(a.dados_atualizados_em)}</dd>
                    {ultima && (
                      <>
                        <dt>Última execução</dt>
                        <dd>
                          {instante(ultima.inicio)}
                          {ultima.fim && ` a ${instante(ultima.fim)}`}
                        </dd>
                        <dt>Registros processados</dt>
                        <dd>{numero(ultima.registros)}</dd>
                      </>
                    )}
                    {ultima?.erro && (
                      <>
                        <dt>Tipo do erro</dt>
                        <dd>{ultima.erro}</dd>
                      </>
                    )}
                  </dl>
                </section>
              )
            })}
          </div>
        )}
      </Com>
      <p className="nota">
        O histórico de execuções começou em 30/11/2026. Cargas anteriores aparecem só pela data da
        última gravação.
      </p>
    </Pagina>
  )
}
