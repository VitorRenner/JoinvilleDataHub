import { useEffect, useRef, useState, type FormEvent } from 'react'
import type { Conversa } from '../api/useConversa'
import { Pagina } from '../componentes/Pecas'

const SUGESTOES = [
  'Qual setor mais gerou empregos no último mês?',
  'Quantas empresas ativas existem em Joinville?',
  'Qual é o salário médio na indústria?',
  'Qual é a população de Joinville?',
]
const MINIMO = 3
const MAXIMO = 300

export default function Chat({ conversa }: { conversa: Conversa }) {
  const { mensagens, pensando } = conversa
  const [texto, setTexto] = useState('')
  const fim = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (mensagens.length > 0) fim.current?.scrollIntoView({ block: 'end' })
  }, [mensagens, pensando])

  function perguntar(pergunta: string) {
    const limpa = pergunta.trim()
    if (limpa.length < MINIMO || pensando) return
    setTexto('')
    conversa.perguntar(limpa)
  }

  return (
    <Pagina
      titulo="Perguntar"
      resumo="O assistente consulta os mesmos dados do painel e cita a fonte e o período. Cada pergunta é independente da anterior."
    >
      <section className="chat">
        <div className="conversa" role="log" aria-live="polite" aria-label="Conversa">
          {mensagens.length === 0 && (
            <ul className="sugestoes">
              {SUGESTOES.map((s) => (
                <li key={s}>
                  <button type="button" onClick={() => perguntar(s)}>
                    {s}
                  </button>
                </li>
              ))}
            </ul>
          )}
          {mensagens.map((m, i) => (
            <div key={i} className={`balao ${m.de}`}>
              {m.texto}
            </div>
          ))}
          {pensando && <div className="balao assistente">Consultando os dados…</div>}
          <div ref={fim} />
        </div>
        <form
          onSubmit={(e: FormEvent) => {
            e.preventDefault()
            perguntar(texto)
          }}
        >
          <label htmlFor="pergunta" className="so-leitor">
            Sua pergunta
          </label>
          <input
            id="pergunta"
            value={texto}
            maxLength={MAXIMO}
            placeholder="Pergunte sobre emprego, empresas, salários, população ou PIB"
            autoComplete="off"
            onChange={(e) => setTexto(e.target.value)}
          />
          <button
            type="submit"
            className="botao"
            disabled={pensando || texto.trim().length < MINIMO}
          >
            Enviar
          </button>
        </form>
        <p className="nota">
          Não escreva dados pessoais: a pergunta é enviada ao Gemini, do Google. Confira números
          importantes nas telas das fontes.
        </p>
      </section>
    </Pagina>
  )
}
