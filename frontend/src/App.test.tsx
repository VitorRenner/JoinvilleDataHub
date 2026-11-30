import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { limparCache } from './api/useDados'
import { App } from './App'

type Respostas = Record<string, { status: number; corpo: unknown }>
let respostas: Respostas
const USUARIO = { status: 200, corpo: { email: 'pessoa@exemplo.com', expira_em: Date.now() / 1000 + 3600 } }
const VENCIDA = { status: 401, corpo: { detail: 'Entre com seu email para continuar.' } }

beforeEach(() => {
  respostas = {}
  Element.prototype.scrollIntoView = vi.fn()
  vi.stubGlobal('fetch', (url: string) => {
    const r = respostas[url.split('?')[0]!] ?? { status: 503, corpo: { detail: 'Fora do ar' } }
    return Promise.resolve(new Response(JSON.stringify(r.corpo), { status: r.status }))
  })
})
afterEach(() => {
  cleanup()
  limparCache()
  vi.unstubAllGlobals()
})

const abrir = (rota: string) =>
  render(
    <MemoryRouter initialEntries={[rota]}>
      <App />
    </MemoryRouter>,
  )

describe('acesso', () => {
  it('entra com email e código', async () => {
    respostas = {
      '/auth/eu': VENCIDA,
      '/auth/codigo': { status: 202, corpo: { mensagem: 'Se autorizado, o código chega.' } },
      '/auth/entrar': USUARIO,
    }
    abrir('/chat')
    fireEvent.change(await screen.findByLabelText('Email'), {
      target: { value: 'pessoa@exemplo.com' },
    })
    fireEvent.click(screen.getByText('Receber código'))
    fireEvent.change(await screen.findByLabelText(/Código de 6 dígitos/), {
      target: { value: '123456' },
    })
    fireEvent.click(screen.getByText('Entrar'))
    expect(await screen.findByText('pessoa@exemplo.com')).toBeTruthy()
  })

  it('mostra o erro do código e deixa tentar de novo', async () => {
    respostas = {
      '/auth/eu': VENCIDA,
      '/auth/codigo': { status: 202, corpo: { mensagem: 'ok' } },
      '/auth/entrar': { status: 401, corpo: { detail: 'Código inválido ou vencido.' } },
    }
    abrir('/')
    fireEvent.change(await screen.findByLabelText('Email'), { target: { value: 'a@b.co' } })
    fireEvent.click(screen.getByText('Receber código'))
    fireEvent.change(await screen.findByLabelText(/Código/), { target: { value: '000000' } })
    fireEvent.click(screen.getByText('Entrar'))
    expect((await screen.findByRole('alert')).textContent).toBe('Código inválido ou vencido.')
  })

  it('servidor fora do ar não é confundido com sessão vencida', async () => {
    abrir('/')
    expect((await screen.findByRole('alert')).textContent).toContain('Fora do ar')
    expect(screen.queryByLabelText('Email')).toBeNull()
  })

  it('sessão vencida no meio do uso volta ao login', async () => {
    respostas = { '/auth/eu': USUARIO, '/rfb/': VENCIDA }
    abrir('/rfb')
    expect(await screen.findByText('Sua sessão terminou. Entre de novo.')).toBeTruthy()
    expect(screen.getByLabelText('Email')).toBeTruthy()
  })

  it('sessão que vence com a aba aberta volta ao login', async () => {
    respostas = {
      '/auth/eu': { status: 200, corpo: { email: 'a@b.co', expira_em: Date.now() / 1000 + 0.2 } },
    }
    abrir('/chat')
    expect(await screen.findByText('Sua sessão terminou. Entre de novo.')).toBeTruthy()
  })

  it('resposta atrasada não aparece para a próxima pessoa', async () => {
    let responder: (resposta: Response) => void = () => {}
    const normal = globalThis.fetch
    vi.stubGlobal('fetch', (url: string) =>
      url === '/perguntar'
        ? new Promise<Response>((r) => (responder = r))
        : normal(url),
    )
    respostas = {
      '/auth/eu': USUARIO,
      '/auth/sair': { status: 200, corpo: { mensagem: 'ok' } },
      '/auth/codigo': { status: 202, corpo: { mensagem: 'ok' } },
      '/auth/entrar': USUARIO,
    }
    abrir('/chat')
    fireEvent.change(await screen.findByLabelText('Sua pergunta'), { target: { value: 'teste' } })
    fireEvent.click(screen.getByText('Enviar'))
    fireEvent.click(screen.getByText('Sair'))
    fireEvent.change(await screen.findByLabelText('Email'), { target: { value: 'b@b.co' } })
    fireEvent.click(screen.getByText('Receber código'))
    fireEvent.change(await screen.findByLabelText(/Código/), { target: { value: '123456' } })
    fireEvent.click(screen.getByText('Entrar'))
    await screen.findByLabelText('Sua pergunta')
    responder(new Response(JSON.stringify({ resposta: 'SEGREDO DA OUTRA PESSOA' })))
    await new Promise((r) => setTimeout(r, 50))
    expect(screen.queryByText('SEGREDO DA OUTRA PESSOA')).toBeNull()
  })

  it('trocar de tela não permite pergunta duplicada', async () => {
    let chamadas = 0
    const normal = globalThis.fetch
    vi.stubGlobal('fetch', (url: string) =>
      url === '/perguntar' ? (chamadas++, new Promise<Response>(() => {})) : normal(url),
    )
    respostas = { '/auth/eu': USUARIO }
    abrir('/chat')
    fireEvent.change(await screen.findByLabelText('Sua pergunta'), { target: { value: 'teste' } })
    fireEvent.click(screen.getByText('Enviar'))
    fireEvent.click(screen.getByText('Privacidade'))
    fireEvent.click(screen.getAllByText('Perguntar')[0]!)
    expect(await screen.findByText('Consultando os dados…')).toBeTruthy()
    fireEvent.change(screen.getByLabelText('Sua pergunta'), { target: { value: 'de novo' } })
    fireEvent.click(screen.getByText('Enviar'))
    expect(chamadas).toBe(1)
  })

  it('se o servidor não confirmar, não finge que saiu', async () => {
    const alerta = vi.fn()
    vi.stubGlobal('alert', alerta)
    respostas = { '/auth/eu': USUARIO }
    abrir('/chat')
    fireEvent.click(await screen.findByText('Sair'))
    await vi.waitFor(() => expect(alerta).toHaveBeenCalledOnce())
    expect(screen.getByText('pessoa@exemplo.com')).toBeTruthy()
  })
})

describe('telas', () => {
  it('uma fonte fora do ar não derruba as outras', async () => {
    respostas = {
      '/auth/eu': USUARIO,
      '/cempre/': {
        status: 200,
        corpo: [
          {
            ano: '2024',
            setor: 'C Indústrias',
            unidades_locais: 5,
            pessoal_ocupado: null,
            salario_medio: 4494.44,
          },
        ],
      },
    }
    abrir('/area?setor=C')
    expect((await screen.findAllByText(/4\.494,44/)).length).toBeGreaterThan(0)
    expect(await screen.findByText(/CAGED: Fora do ar/)).toBeTruthy()
    expect(await screen.findByText(/Receita Federal: Fora do ar/)).toBeTruthy()
    // pessoal_ocupado null aparece como ausente, nunca como zero
    expect(screen.getAllByText('sem dado').length).toBeGreaterThan(0)
  })

  it('chat mostra a resposta como texto, sem interpretar HTML', async () => {
    respostas = {
      '/auth/eu': USUARIO,
      '/perguntar': { status: 200, corpo: { resposta: 'Saldo de 132.\n<b>Fonte: CAGED</b>' } },
    }
    abrir('/chat')
    fireEvent.change(await screen.findByLabelText('Sua pergunta'), {
      target: { value: 'Como está o emprego?' },
    })
    fireEvent.click(screen.getByText('Enviar'))
    expect(await screen.findByText(/<b>Fonte: CAGED<\/b>/)).toBeTruthy()
  })

  it('chat mostra erro legível', async () => {
    respostas = {
      '/auth/eu': USUARIO,
      '/perguntar': { status: 422, corpo: { detail: [{ msg: 'x' }] } },
    }
    abrir('/chat')
    fireEvent.change(await screen.findByLabelText('Sua pergunta'), { target: { value: 'teste' } })
    fireEvent.click(screen.getByText('Enviar'))
    expect(await screen.findByText('Dados inválidos.')).toBeTruthy()
  })
})
