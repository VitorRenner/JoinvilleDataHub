import json
import re

SEM_TEXTO = "Não consegui escrever essa resposta em texto. Tente reformular a pergunta."

_LEITOR = json.JSONDecoder()


def _sem_json(texto: str) -> str:
    """Remove trechos que são JSON de verdade; "[2026]" é só um número."""

    partes = []
    i = 0
    while i < len(texto):
        if texto[i] in "{[":
            try:
                valor, fim = _LEITOR.raw_decode(texto, i)
            except ValueError:
                pass
            else:
                if isinstance(valor, dict) or any(
                    isinstance(item, (dict, list, str)) for item in valor
                ):
                    i = fim
                    continue
        partes.append(texto[i])
        i += 1
    return "".join(partes)


def texto_humano(texto: str) -> str:
    """
    Garante resposta em texto comum: sem JSON, sem markdown e sem { } [ ].

    As instruções já pedem isso ao modelo, mas instrução não é garantia.
    """

    original = texto.strip()

    # Linha que é só a cerca (```json); cerca na mesma linha do texto perde
    # apenas os acentos graves, mais abaixo
    texto = re.sub(r"^[ \t]*```\w*[ \t]*$", "", original, flags=re.MULTILINE)
    # Link de markdown vira só o rótulo
    texto = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", texto)
    texto = _sem_json(texto)

    # Tabela: some a linha de traços e as colunas são separadas por ponto
    texto = re.sub(r"^[ \t]*\|?[ \t:|-]*--[ \t:|-]*$", "", texto, flags=re.MULTILINE)
    texto = re.sub(r"^[ \t]*\|[ \t]*|[ \t]*\|[ \t]*$", "", texto, flags=re.MULTILINE)
    texto = re.sub(r"[ \t]*\|[ \t]*", " · ", texto)

    texto = re.sub(r"[{}\[\]`]|\*\*|__", "", texto)
    texto = re.sub(r"(?<![\w*])([*_])(\S(?:[^*_\n]*\S)?)\1(?![\w*])", r"\2", texto)
    texto = re.sub(r"^#+[ \t]+", "", texto, flags=re.MULTILINE)
    # "- 201" é número negativo, não item de lista
    texto = re.sub(r"^[ \t]*[*-][ \t]+(?!\d)", "• ", texto, flags=re.MULTILINE)
    texto = re.sub(r"\n{3,}", "\n\n", texto).strip()

    return texto or (SEM_TEXTO if original else "")
