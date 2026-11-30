import { useCallback, useRef, useState } from 'react'
import { api, ErroApi } from './cliente'

export interface Mensagem {
  de: 'pessoa' | 'assistente' | 'erro'
  texto: string
}

export interface Conversa {
  mensagens: Mensagem[]
  pensando: boolean
  perguntar: (pergunta: string) => void
  limpar: () => void
}

export function useConversa(): Conversa {
  const [mensagens, setMensagens] = useState<Mensagem[]>([])
  const [pensando, setPensando] = useState(false)
  // Muda ao sair: resposta de uma sessão anterior é descartada
  const geracao = useRef(0)
  const ocupado = useRef(false)

  const perguntar = useCallback((pergunta: string) => {
    if (ocupado.current) return
    const atual = geracao.current
    const acrescentar = (m: Mensagem) => setMensagens((lista) => [...lista, m])

    ocupado.current = true
    setPensando(true)
    acrescentar({ de: 'pessoa', texto: pergunta })
    api
      .perguntar(pergunta)
      .then(
        ({ resposta }): Mensagem => ({ de: 'assistente', texto: resposta }),
        (e: unknown): Mensagem => ({
          de: 'erro',
          texto: e instanceof ErroApi ? e.message : 'Erro inesperado.',
        }),
      )
      .then((mensagem) => {
        if (geracao.current !== atual) return
        acrescentar(mensagem)
        ocupado.current = false
        setPensando(false)
      })
  }, [])

  const limpar = useCallback(() => {
    geracao.current += 1
    ocupado.current = false
    setMensagens([])
    setPensando(false)
  }, [])

  return { mensagens, pensando, perguntar, limpar }
}
