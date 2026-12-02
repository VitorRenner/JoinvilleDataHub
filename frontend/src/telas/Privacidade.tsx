import { Link } from 'react-router'

export function Privacidade() {
  return (
    <article className="texto">
      <h1>Privacidade</h1>
      <h2>O que guardamos sobre você</h2>
      <p>
        Só o seu email, enquanto a sessão está aberta (até 8 horas). Ao sair, ela é apagada; se
        vencer, é apagada no próximo pedido de código feito no sistema.
      </p>
      <p>
        O pedido de código guarda uma versão embaralhada do email e do endereço de rede, para
        limitar abusos. Ela é apagada depois de 24 horas, no próximo pedido de código.
      </p>
      <p>
        Na versão publicada na internet, o servidor (Vercel) e o banco (Neon) ficam em São Paulo.
        Uma cópia de segurança, só com os dados públicos e sem nenhum dado pessoal, fica no Google
        Cloud, nos Estados Unidos. O código de acesso é enviado pelo Gmail.
      </p>
      <h2>Cookies</h2>
      <p>
        Um único cookie, o da sessão, inacessível a scripts. Não há rastreadores nem conteúdo de
        terceiros no painel.
      </p>
      <h2>Perguntas ao assistente</h2>
      <p>
        A pergunta é enviada ao Gemini, do Google, para ser respondida. Não escreva dados pessoais.
        O painel não guarda a conversa: ela some ao sair ou recarregar a página.
      </p>
      <h2>Dados exibidos</h2>
      <p>
        São dados públicos e agregados por período e setor. Não há informação de pessoas, e o
        cadastro de sócios da Receita Federal não é usado.
      </p>
      <p>
        <Link to="/">Voltar</Link>
      </p>
    </article>
  )
}
