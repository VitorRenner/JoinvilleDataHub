import type { Automacao, Caged, CagedMes, Cempre, Ibge, Rfb, Usuario } from './tipos'

export const SESSAO_VENCIDA = 'sessao-vencida'

export class ErroApi extends Error {
  constructor(
    readonly status: number,
    mensagem: string,
  ) {
    super(mensagem)
  }
}

const PADRAO: Record<number, string> = {
  0: 'Sem conexão com o servidor.',
  401: 'Sua sessão terminou. Entre de novo.',
  422: 'Dados inválidos.',
  429: 'Muitos pedidos seguidos. Aguarde um pouco.',
}

async function pedir<T>(caminho: string, corpo?: unknown, limiteMs = 60_000): Promise<T> {
  let resposta: Response
  try {
    resposta = await fetch(caminho, {
      method: corpo === undefined ? 'GET' : 'POST',
      headers: corpo === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
      credentials: 'same-origin',
      signal: AbortSignal.timeout(limiteMs),
    })
  } catch (erro) {
    const demorou = erro instanceof DOMException && erro.name === 'TimeoutError'
    throw new ErroApi(0, demorou ? 'O servidor demorou demais para responder.' : PADRAO[0]!)
  }

  if (!resposta.ok) {
    const detalhe: unknown = await resposta
      .json()
      .then((json: { detail?: unknown }) => json.detail)
      .catch(() => undefined)
    if (resposta.status === 401 && !caminho.startsWith('/auth/')) {
      window.dispatchEvent(new Event(SESSAO_VENCIDA))
    }
    throw new ErroApi(
      resposta.status,
      // O 422 do FastAPI devolve uma lista, que não é texto para a pessoa
      typeof detalhe === 'string'
        ? detalhe
        : (PADRAO[resposta.status] ?? 'O servidor não conseguiu responder.'),
    )
  }
  return (await resposta.json()) as T
}

const TAMANHO_PAGINA = 1000

async function pedirTudo<T>(caminho: string): Promise<T[]> {
  const tudo: T[] = []
  for (;;) {
    const pagina = await pedir<T[]>(`${caminho}?skip=${tudo.length}&limit=${TAMANHO_PAGINA}`)
    tudo.push(...pagina)
    if (pagina.length < TAMANHO_PAGINA) return tudo
  }
}

// O agente pode levar até 5 passos com 3 tentativas de 10 s cada
const LIMITE_PERGUNTA_MS = 160_000

export const api = {
  eu: () => pedir<Usuario>('/auth/eu'),
  pedirCodigo: (email: string) => pedir<{ mensagem: string }>('/auth/codigo', { email }),
  entrar: (email: string, codigo: string) => pedir<Usuario>('/auth/entrar', { email, codigo }),
  sair: () => pedir<{ mensagem: string }>('/auth/sair', {}),
  perguntar: (pergunta: string) => pedir<{ resposta: string }>('/perguntar', { pergunta }, LIMITE_PERGUNTA_MS),
}

export const fontes = {
  caged: () => pedirTudo<Caged>('/caged/'),
  cagedSerie: () => pedir<CagedMes[]>('/caged/serie'),
  cempre: () => pedirTudo<Cempre>('/cempre/'),
  rfb: () => pedirTudo<Rfb>('/rfb/'),
  ibge: () => pedirTudo<Ibge>('/ibge/'),
  automacoes: () => pedir<Automacao[]>('/automacoes'),
}

export type Fonte = keyof typeof fontes
export type DadosDe<F extends Fonte> = Awaited<ReturnType<(typeof fontes)[F]>>
