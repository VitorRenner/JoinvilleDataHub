import type { Automacao } from '../api/tipos'

const TEXTOS: Record<string, { texto: string; classe: string }> = {
  sucesso: { texto: '✓ última execução com sucesso', classe: 'ok' },
  erro: { texto: '✕ última execução com erro', classe: 'ruim' },
  executando: { texto: '… em execução', classe: 'neutra' },
  interrompida: { texto: '! última execução interrompida', classe: 'ruim' },
}

/** Sem histórico, não dá para dizer se a automação está rodando. */
export function situacaoDe({ ultima_execucao }: Automacao) {
  return (
    (ultima_execucao && TEXTOS[ultima_execucao.situacao]) ?? {
      texto: 'nenhuma execução registrada',
      classe: 'neutra',
    }
  )
}
