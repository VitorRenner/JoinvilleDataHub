export type Celula = string | number | null

/** CSV para o Excel em português: ponto e vírgula, vírgula decimal e BOM. */
export function paraCsv(titulos: string[], linhas: Celula[][]): string {
  const celula = (valor: Celula) => {
    if (valor === null) return ''
    const texto = typeof valor === 'number' ? String(valor).replace('.', ',') : valor
    return /[";\n]/.test(texto) ? `"${texto.replaceAll('"', '""')}"` : texto
  }
  return '\uFEFF' + [titulos, ...linhas].map((l) => l.map(celula).join(';')).join('\r\n')
}

export function baixar(nome: string, conteudo: string) {
  const url = URL.createObjectURL(new Blob([conteudo], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = nome
  link.click()
  URL.revokeObjectURL(url)
}
