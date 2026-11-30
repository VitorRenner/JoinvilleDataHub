import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import { Route, Routes } from 'react-router'
import { api, ErroApi, SESSAO_VENCIDA } from './api/cliente'
import type { Usuario } from './api/tipos'
import { limparCache } from './api/useDados'
import { useConversa } from './api/useConversa'
import { Carregando, Erro } from './componentes/Estado'
import { Layout } from './componentes/Layout'
import { Entrar } from './telas/Entrar'
import { Privacidade } from './telas/Privacidade'

// Telas com gráfico só baixam o código quando abertas
const VisaoGeral = lazy(() => import('./telas/VisaoGeral'))
const Caged = lazy(() => import('./telas/Caged'))
const Cempre = lazy(() => import('./telas/Cempre'))
const Rfb = lazy(() => import('./telas/Rfb'))
const Ibge = lazy(() => import('./telas/Ibge'))
const PorArea = lazy(() => import('./telas/PorArea'))
const Integrada = lazy(() => import('./telas/Integrada'))
const Automacoes = lazy(() => import('./telas/Automacoes'))
const Chat = lazy(() => import('./telas/Chat'))

type Acesso =
  | { situacao: 'verificando' }
  | { situacao: 'fora'; aviso?: string }
  | { situacao: 'erro'; mensagem: string }
  | { situacao: 'dentro'; usuario: Usuario }

export function App() {
  const [acesso, setAcesso] = useState<Acesso>({ situacao: 'verificando' })
  // Fica aqui para a conversa sobreviver à troca de tela; some ao sair
  const conversa = useConversa()
  const { limpar } = conversa

  const sairDaTela = useCallback((aviso?: string) => {
    limparCache()
    limpar()
    setAcesso({ situacao: 'fora', aviso })
  }, [limpar])

  const verificar = useCallback(() => {
    api.eu().then(
      (usuario) => setAcesso({ situacao: 'dentro', usuario }),
      (erro: unknown) =>
        erro instanceof ErroApi && erro.status === 401
          ? setAcesso({ situacao: 'fora' })
          : setAcesso({
              situacao: 'erro',
              mensagem: erro instanceof ErroApi ? erro.message : 'Erro inesperado.',
            }),
    )
  }, [])

  useEffect(verificar, [verificar])

  useEffect(() => {
    const aoVencer = () => sairDaTela('Sua sessão terminou. Entre de novo.')
    window.addEventListener(SESSAO_VENCIDA, aoVencer)
    return () => window.removeEventListener(SESSAO_VENCIDA, aoVencer)
  }, [sairDaTela])

  const expiraEm = acesso.situacao === 'dentro' ? acesso.usuario.expira_em : null
  useEffect(() => {
    if (expiraEm === null) return
    const falta = expiraEm * 1000 - Date.now()
    const relogio = setTimeout(
      () => sairDaTela('Sua sessão terminou. Entre de novo.'),
      Math.max(falta, 0),
    )
    return () => clearTimeout(relogio)
  }, [expiraEm, sairDaTela])

  if (acesso.situacao === 'verificando') return <Carregando />
  if (acesso.situacao === 'erro') {
    return (
      <main className="centro">
        <Erro
          mensagem={acesso.mensagem}
          tentarDeNovo={() => {
            setAcesso({ situacao: 'verificando' })
            verificar()
          }}
        />
      </main>
    )
  }
  if (acesso.situacao === 'fora') {
    return (
      <Routes>
        <Route path="/privacidade" element={<Privacidade />} />
        <Route
          path="*"
          element={
            <Entrar
              aviso={acesso.aviso}
              aoEntrar={(usuario) => setAcesso({ situacao: 'dentro', usuario })}
            />
          }
        />
      </Routes>
    )
  }

  const sair = () =>
    api.sair().then(
      () => sairDaTela('Você saiu.'),
      // Sem confirmação do servidor a sessão continua aberta: não fingir saída
      (erro: unknown) => {
        window.alert(
          `Não foi possível sair: ${erro instanceof ErroApi ? erro.message : 'erro inesperado.'}`,
        )
      },
    )

  return (
    <Layout email={acesso.usuario.email} aoSair={sair}>
      <Suspense fallback={<Carregando />}>
        <Routes>
          <Route index element={<VisaoGeral />} />
          <Route path="caged" element={<Caged />} />
          <Route path="cempre" element={<Cempre />} />
          <Route path="rfb" element={<Rfb />} />
          <Route path="ibge" element={<Ibge />} />
          <Route path="area" element={<PorArea />} />
          <Route path="integrada" element={<Integrada />} />
          <Route path="automacoes" element={<Automacoes />} />
          <Route path="chat" element={<Chat conversa={conversa} />} />
          <Route path="privacidade" element={<Privacidade />} />
          <Route path="*" element={<p>Página não encontrada.</p>} />
        </Routes>
      </Suspense>
    </Layout>
  )
}
