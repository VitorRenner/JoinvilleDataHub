import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { api, ErroApi } from '../api/cliente'
import type { Usuario } from '../api/tipos'

export function Entrar({
  aviso,
  aoEntrar,
}: {
  aviso?: string
  aoEntrar: (usuario: Usuario) => void
}) {
  const [email, setEmail] = useState('')
  const [codigo, setCodigo] = useState('')
  const [etapa, setEtapa] = useState<'email' | 'codigo'>('email')
  const [mensagem, setMensagem] = useState(aviso ?? '')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setErro('')
    setEnviando(true)
    try {
      if (etapa === 'email') {
        setMensagem((await api.pedirCodigo(email.trim())).mensagem)
        setEtapa('codigo')
      } else {
        aoEntrar(await api.entrar(email.trim(), codigo))
      }
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Erro inesperado.')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <main className="centro">
      <form className="entrar" onSubmit={enviar}>
        <img src="/painel/icone.svg" alt="" width="44" height="44" />
        <h1>Joinville Data Hub</h1>
        <p>Dados oficiais da economia de Joinville em um só lugar.</p>
        {mensagem && (
          <p className="mensagem" role="status">
            {mensagem}
          </p>
        )}
        {etapa === 'email' ? (
          <label>
            Email
            <input
              key="email"
              type="email"
              name="email"
              autoComplete="email"
              required
              maxLength={254}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
        ) : (
          <label>
            Código de 6 dígitos para {email}
            <input
              key="codigo"
              name="codigo"
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="[0-9]{6}"
              maxLength={6}
              required
              autoFocus
              value={codigo}
              onChange={(e) => setCodigo(e.target.value.replace(/\D/g, ''))}
            />
          </label>
        )}
        {erro && (
          <p className="erro" role="alert">
            {erro}
          </p>
        )}
        <button type="submit" className="botao" disabled={enviando}>
          {enviando ? 'Aguarde…' : etapa === 'email' ? 'Receber código' : 'Entrar'}
        </button>
        {etapa === 'codigo' && (
          <button
            type="button"
            className="botao-leve"
            onClick={() => {
              setEtapa('email')
              setCodigo('')
              setErro('')
              setMensagem('')
            }}
          >
            Usar outro email ou pedir novo código
          </button>
        )}
        <Link to="/privacidade">Privacidade</Link>
      </form>
    </main>
  )
}
