"""A tabela de casos — o tipo e os ajudantes (port de `casos.ts` do `@sbissoli/mcp-tool-tests`).

Um caso tem argumentos FIXOS e um `check` que afirma CONTEÚDO em que um leitor confiaria (o id, a
contagem, a substância, a unidade), nunca só "não deu isError". Os ajudantes usam `assert` puro, não
fixtures do pytest, para o gravador (`scripts/record_tool_fixtures.py`) importar a tabela fora do pytest.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

Json = Any


@dataclass(frozen=True)
class CasoDeTool:
    """Um caso de uma tool; `id` é único e é também o nome do arquivo de gravação."""

    id: str
    tool: str
    args: dict[str, Any]
    # De onde a tool lê: as camadas do portal (`ocorrencias`, `afloramentos`, `litoestratigrafia`) ou
    # `local` (a referência embutida no pacote, sem rede).
    fontes: tuple[str, ...]
    # O que o check protege, numa linha (vai no nome do teste).
    protege: str
    check: Callable[[Json, str], None] = field(repr=False)


def algum(xs: Iterable[Any] | None, pred: Callable[[Any], bool], oque: str) -> None:
    """Algum elemento da lista satisfaz o predicado."""
    assert isinstance(xs, list), f"{oque}: esperava uma lista"
    assert any(pred(x) for x in xs), f"{oque}: nenhum elemento casou"


def todos(xs: Iterable[Any] | None, pred: Callable[[Any], bool], oque: str) -> None:
    """Lista não vazia em que todos os elementos satisfazem o predicado (o primeiro que falha vai na mensagem)."""
    assert isinstance(xs, list) and xs, f"{oque}: esperava uma lista não vazia"
    fora = [x for x in xs if not pred(x)]
    assert not fora, f"{oque}: {len(fora)} elemento(s) fora do critério — {json.dumps(fora[0], ensure_ascii=False)[:200]}"


def contem(texto: Any, trecho: str, oque: str) -> None:
    """O texto contém o trecho."""
    assert isinstance(texto, str), f"{oque}: esperava texto"
    assert trecho in texto, f'{oque}: não contém "{trecho}"'
