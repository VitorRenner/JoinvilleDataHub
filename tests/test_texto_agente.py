import pytest

from src.agent.texto import SEM_TEXTO, texto_humano


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("Saldo de 132 empregos.", "Saldo de 132 empregos."),
        ("**Saldo** de `132`", "Saldo de 132"),
        ("## Título\n- item", "Título\n• item"),
        ("Veja [CAGED](http://x)", "Veja CAGED"),
        ("Saldo de -201 empregos", "Saldo de -201 empregos"),
        ("- 201 empregos", "- 201 empregos"),
        ("#1 no ranking", "#1 no ranking"),
        ("```Saldo de 132```", "Saldo de 132"),
        ('Segue:\n```json\n{"saldo": 1}\n```', "Segue:"),
        ('Saldo {"a": [1, {"b": 2}]} fim', "Saldo  fim"),
        ("*forte* e _leve_, populacao_estimada", "forte e leve, populacao_estimada"),
        ("  * sub", "• sub"),
        ("| A | B |\n|---|---|\n| 1 | 2 |", "A · B\n\n1 · 2"),
        ("", ""),
        ("Setor {C} [2026]", "Setor C 2026"),
        ('{"saldo": 1}', SEM_TEXTO),
        ('```json\n[{"saldo": 1}]\n```', SEM_TEXTO),
    ],
)
def test_texto_humano(entrada, esperado):
    assert texto_humano(entrada) == esperado


@pytest.mark.parametrize("entrada", ["{quebrado", "a [b {c} d] e", "[]", "{}"])
def test_nunca_sobra_chave_nem_colchete(entrada):
    assert not set(texto_humano(entrada)) & set("{}[]")
