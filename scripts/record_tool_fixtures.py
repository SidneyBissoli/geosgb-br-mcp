"""Grava a resposta REAL do portal do SGB para cada caso de `tests/support/tool_cases.py`, em
`tests/fixtures/tools/<id>.json` (ou `.json.gz` acima de 64 KB) — a camada 3 reproduz daqui.

    python scripts/record_tool_fixtures.py            # todos os casos
    python scripts/record_tool_fixtures.py <id> ...   # só estes

Só grava o caso cujo `check` PASSA contra a fonte ao vivo: gravação que reprova o próprio caso não
serve de verdade a ninguém. Port de `gravarCasos` do `@sbissoli/mcp-tool-tests`.
"""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from tests.support.cliente import chamar_tool_ou_falhar  # noqa: E402
from tests.support.gravacao import escrever_gravacao, gravar  # noqa: E402
from tests.support.tool_cases import TOOL_CASES  # noqa: E402

PASTA = RAIZ / "tests" / "fixtures" / "tools"


async def gravar_casos(ids: list[str]) -> int:
    desconhecidos = set(ids) - {c.id for c in TOOL_CASES}
    if desconhecidos:
        print(f"caso desconhecido: {sorted(desconhecidos)}", file=sys.stderr)
        return 2
    PASTA.mkdir(parents=True, exist_ok=True)
    falhas = 0
    for c in TOOL_CASES:
        if ids and c.id not in ids:
            continue
        instante = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        with pytest.MonkeyPatch.context() as mp, gravar(mp) as g:
            try:
                r = await chamar_tool_ou_falhar(c.tool, c.args)
                c.check(r.estruturado, r.texto)
            except AssertionError as exc:
                falhas += 1
                print(f"  NÃO gravado  {c.id}: {exc}")
                continue
        arquivo = escrever_gravacao(
            PASTA / c.id,
            {"caso": c.id, "tool": c.tool, "args": c.args, "gravadoEm": instante, "interacoes": g.interacoes},
        )
        print(f"  gravado      {c.id}: {len(g.interacoes)} ida(s) → {arquivo.name}")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(gravar_casos(sys.argv[1:])))
