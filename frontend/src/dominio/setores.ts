// Seções da CNAE 2.0, a chave comum entre CAGED, CEMPRE e RFB
export const SETORES: Record<string, string> = {
  A: 'Agropecuária',
  B: 'Indústrias extrativas',
  C: 'Indústria de transformação',
  D: 'Eletricidade e gás',
  E: 'Água, esgoto e resíduos',
  F: 'Construção',
  G: 'Comércio e reparação de veículos',
  H: 'Transporte e armazenagem',
  I: 'Alojamento e alimentação',
  J: 'Informação e comunicação',
  K: 'Finanças e seguros',
  L: 'Atividades imobiliárias',
  M: 'Serviços profissionais e técnicos',
  N: 'Serviços administrativos',
  O: 'Administração pública',
  P: 'Educação',
  Q: 'Saúde e serviços sociais',
  R: 'Artes, cultura e esporte',
  S: 'Outros serviços',
  T: 'Serviços domésticos',
  U: 'Organismos internacionais',
}

export const TOTAL = 'Total'

/** "C" ou "C Indústrias de transformação" viram "C"; "Total" vira null. */
export function letraDoSetor(setor: string): string | null {
  const letra = setor.trim().charAt(0).toUpperCase()
  const resto = setor.trim().charAt(1)
  return Object.hasOwn(SETORES, letra) && (resto === '' || resto === ' ') ? letra : null
}

export function nomeDoSetor(setor: string): string {
  const letra = letraDoSetor(setor)
  return letra ? SETORES[letra]! : setor
}
