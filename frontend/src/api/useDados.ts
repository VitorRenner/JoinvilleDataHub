import { useCallback, useEffect, useState } from 'react'
import { ErroApi, fontes, type DadosDe, type Fonte } from './cliente'

// Os dados mudam no máximo uma vez por dia: uma busca por fonte e por visita
const cache = new Map<Fonte, Promise<unknown>>()

export function limparCache() {
  cache.clear()
}

function buscar<F extends Fonte>(fonte: F): Promise<DadosDe<F>> {
  let pedido = cache.get(fonte)
  if (!pedido) {
    pedido = fontes[fonte]()
    cache.set(fonte, pedido)
    // Erro não fica guardado: a próxima tentativa busca de novo
    pedido.catch(() => cache.delete(fonte))
    // A situação das automações muda a qualquer hora: só evita pedido repetido
    if (fonte === 'automacoes') pedido.then(() => cache.delete(fonte), () => {})
  }
  return pedido as Promise<DadosDe<F>>
}

export interface Estado<T> {
  dados?: T
  erro?: string
  tentarDeNovo: () => void
}

export function useDados<F extends Fonte>(fonte: F): Estado<DadosDe<F>> {
  const [estado, setEstado] = useState<{ dados?: DadosDe<F>; erro?: string }>({})
  const [tentativa, setTentativa] = useState(0)

  useEffect(() => {
    let ativo = true
    buscar(fonte).then(
      (dados) => ativo && setEstado({ dados }),
      (erro: unknown) =>
        ativo &&
        setEstado({ erro: erro instanceof ErroApi ? erro.message : 'Erro inesperado.' }),
    )
    return () => {
      ativo = false
    }
  }, [fonte, tentativa])

  const tentarDeNovo = useCallback(() => {
    setEstado({})
    setTentativa((n) => n + 1)
  }, [])

  return { ...estado, tentarDeNovo }
}
