export interface Caged {
  competencia: string
  setor: string
  admissoes: number
  demissoes: number
  saldo: number
}

export type CagedMes = Omit<Caged, 'setor'>

// null = não divulgado pelo IBGE, diferente de zero
export interface Cempre {
  ano: string
  setor: string
  unidades_locais: number | null
  pessoal_ocupado: number | null
  salario_medio: number | null
}

export interface Rfb {
  competencia: string
  setor: string
  ativas: number
  aberturas: number
  encerramentos: number
  ativas_mei: number
  ativas_simples: number
}

export interface Ibge {
  ano: string
  indicador: string
  descricao: string
  valor: number
  unidade: string
}

export interface Automacao {
  fonte: string
  nome: string
  agenda: string
  proxima_execucao: string | null
  ultima_execucao: {
    situacao: string
    inicio: string
    fim: string | null
    registros: number | null
    erro: string | null
  } | null
  ultimo_periodo: string | null
  dados_atualizados_em: string | null
}

export interface Usuario {
  email: string
  expira_em: number
}
