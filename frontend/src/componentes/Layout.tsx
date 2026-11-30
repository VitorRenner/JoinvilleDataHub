import { useState, type ReactNode } from 'react'
import { NavLink, useLocation } from 'react-router'
import { Barreira } from './Estado'

const PAGINAS = [
  { para: '/', nome: 'Visão geral', curto: 'Visão' },
  { para: '/area', nome: 'Por área', curto: 'Áreas' },
  { para: '/integrada', nome: 'Análise integrada', curto: 'Integrada' },
  { para: '/chat', nome: 'Perguntar', curto: 'Perguntar' },
  { para: '/caged', nome: 'CAGED', detalhe: 'emprego' },
  { para: '/cempre', nome: 'CEMPRE', detalhe: 'empresas e salários' },
  { para: '/rfb', nome: 'Receita Federal', detalhe: 'CNPJ' },
  { para: '/ibge', nome: 'IBGE', detalhe: 'população e PIB' },
  { para: '/automacoes', nome: 'Automações' },
  { para: '/privacidade', nome: 'Privacidade' },
]

const ANALISES = PAGINAS.slice(0, 4)
const OUTRAS = PAGINAS.slice(4)

function Links({ paginas }: { paginas: typeof PAGINAS }) {
  return paginas.map(({ para, nome, detalhe }) => (
    <NavLink key={para} to={para} end={para === '/'}>
      {nome}
      {detalhe && <small>{detalhe}</small>}
    </NavLink>
  ))
}

export function Layout({
  email,
  aoSair,
  children,
}: {
  email: string
  aoSair: () => void
  children: ReactNode
}) {
  const { pathname } = useLocation()
  // Guarda em qual página o menu foi aberto: ao navegar, ele fecha sozinho
  const [menuEm, setMenuEm] = useState<string | null>(null)
  const menuAberto = menuEm === pathname

  return (
    <div className="moldura">
      <a className="pular" href="#conteudo">
        Ir para o conteúdo
      </a>
      <header className="topo">
        <NavLink to="/" className="marca">
          <img src="/painel/icone.svg" alt="" width="28" height="28" />
          <span>Joinville Data Hub</span>
        </NavLink>
        <div className="conta">
          <span title={email}>{email}</span>
          <button type="button" onClick={aoSair}>
            Sair
          </button>
        </div>
      </header>

      <nav className="lateral" aria-label="Principal">
        <p>Análises</p>
        <Links paginas={ANALISES} />
        <p>Fontes</p>
        <Links paginas={OUTRAS.slice(0, 4)} />
        <p>Sistema</p>
        <Links paginas={OUTRAS.slice(4)} />
      </nav>

      <main id="conteudo" tabIndex={-1}>
        <Barreira key={pathname}>{children}</Barreira>
      </main>

      {menuAberto && (
        <nav className="folha" aria-label="Mais páginas" id="folha">
          <Links paginas={OUTRAS} />
        </nav>
      )}
      <nav className="inferior" aria-label="Principal (celular)">
        {ANALISES.map(({ para, curto }) => (
          <NavLink key={para} to={para} end={para === '/'}>
            {curto}
          </NavLink>
        ))}
        <button
          type="button"
          aria-expanded={menuAberto}
          aria-controls="folha"
          onClick={() => setMenuEm(menuAberto ? null : pathname)}
        >
          Mais
        </button>
      </nav>
    </div>
  )
}
