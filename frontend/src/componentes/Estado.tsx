import { Component, type ReactNode } from 'react'
import type { Estado } from '../api/useDados'

export function Carregando() {
  return (
    <p className="estado" role="status">
      Carregando…
    </p>
  )
}

export function Erro({ mensagem, tentarDeNovo }: { mensagem: string; tentarDeNovo?: () => void }) {
  return (
    <div className="estado estado-erro" role="alert">
      <p>{mensagem}</p>
      {tentarDeNovo && (
        <button type="button" className="botao-leve" onClick={tentarDeNovo}>
          Tentar de novo
        </button>
      )}
    </div>
  )
}

/** Espera uma fonte. O erro de uma não afeta as outras partes da tela. */
export function Com<T>({
  estado,
  nome,
  children,
}: {
  estado: Estado<T[]>
  nome: string
  children: (dados: T[]) => ReactNode
}) {
  if (estado.erro) {
    return <Erro mensagem={`${nome}: ${estado.erro}`} tentarDeNovo={estado.tentarDeNovo} />
  }
  if (!estado.dados) return <Carregando />
  if (estado.dados.length === 0) return <p className="estado">{nome}: nenhum dado carregado.</p>
  return children(estado.dados)
}

export class Barreira extends Component<{ children: ReactNode }, { quebrou: boolean }> {
  override state = { quebrou: false }

  static getDerivedStateFromError() {
    return { quebrou: true }
  }

  override render() {
    return this.state.quebrou ? (
      <Erro
        mensagem="Esta tela encontrou um erro. As outras continuam funcionando."
        tentarDeNovo={() => window.location.reload()}
      />
    ) : (
      this.props.children
    )
  }
}
