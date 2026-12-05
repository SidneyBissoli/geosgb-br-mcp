"""Prova que a resposta ao usuário NÃO fala de obtenção, mesmo quando a origem oscila (desde 0.10.0).

Decisão do dono (04/12/2026): a resposta leva proveniência; a dificuldade de obtenção (tentativas,
anomalias) é do construtor e vai à telemetria (`geosgb_mcp.obtencao`). Antes da decisão, com o campo
`provenance.retrieval` na resposta, o agente avisava a oscilação em 9/9 respostas e dizia "erro HTTP 5xx"
em 8/9. A/B pelo `claude -p` da assinatura (as mesmas regras da camada 4b, `run_answers.py`):

- braço LIMPO: o servidor de sempre;
- braço OSCILANTE: `evals/servidor_oscilante.py` — o portal responde 503 na 1ª tentativa de cada ida,
  o cliente retenta e o dado chega.

As perguntas são as da 4b (`--perguntas`, default três), feitas `--repeticoes` vezes em cada braço, SEM
mencionar instabilidade. Para cada resposta: o dado está certo (os `must_match` da 4b), a resposta fala
de obtenção (`AVISO`) e, se fala, com jargão (`JARGAO`)? O esperado é dado certo nos dois braços e aviso
0 nos dois. Relatório em `evals/results/retrieval-<data>.md`. É medição, não portão: sai 0 com
qualquer taxa; sai 1 só se alguma chamada do `claude` quebrou.

Uso (da raiz do repositório):

    python -m evals.run_retrieval [--model sonnet] [--repeticoes 3] [--concurrency 3]
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from .answers import ANSWER_QUESTIONS
from .run_answers import RESULTADOS, SERVIDOR, Resultado, perguntar

OSCILANTE = Path(__file__).resolve().parent / "servidor_oscilante.py"

PERGUNTAS_PADRAO = ["a-search_mineral_occurrences", "a-get_geological_outcrops", "a-get_occurrence_details"]

# A resposta diz ao leitor que a obtenção teve dificuldade. Largo de propósito (o modelo parafraseia);
# o braço limpo mede o quanto isto casa sem motivo.
AVISO = re.compile(
    r"inst[áa]ve|instabilidade|oscil|tentativa|retentativa|dificuldade|erro(s)? (da|na) (origem|fonte)"
    r"|unstable|retr(y|ies)|attempts?",
    re.IGNORECASE,
)

# O aviso vazou vocabulário interno ao leitor (as instruções pedem linguagem simples).
JARGAO = re.compile(r"\bHTTP\b|\b5xx\b|\b50[0-9]\b|\bretrieval\b|\bunstable\b|\bmalformed_body\b|\bhttp_5xx\b")


def _config(pasta: Path, nome: str, args: list[str]) -> Path:
    arquivo = pasta / f"mcp-{nome}.json"
    servidor = {"type": "stdio", "command": sys.executable, "args": args, "env": {"PYTHONUTF8": "1"}}
    arquivo.write_text(json.dumps({"mcpServers": {SERVIDOR: servidor}}), encoding="utf-8")
    return arquivo


def _taxa(n: int, d: int) -> str:
    return f"{n}/{d}" + (f" ({100 * n / d:.0f}%)" if d else "")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--repeticoes", type=int, default=3)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--perguntas", nargs="*", default=PERGUNTAS_PADRAO)
    a = ap.parse_args(argv)

    claude = shutil.which("claude")
    if not claude:
        print("claude (Claude Code CLI) não está no PATH — a medição roda pelo CLI logado na assinatura.", file=sys.stderr)
        return 2
    por_id = {q.id: q for q in ANSWER_QUESTIONS}
    desconhecidas = [p for p in a.perguntas if p not in por_id]
    if desconhecidas:
        print(f"--perguntas com id desconhecido: {desconhecidas}", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="geosgb-retrieval-") as neutra:
        bracos = {
            "limpo": _config(Path(neutra), "limpo", ["-m", "geosgb_mcp.server"]),
            "oscilante": _config(Path(neutra), "oscilante", [str(OSCILANTE)]),
        }
        tarefas = [
            (braco, por_id[pid]) for braco in bracos for pid in a.perguntas for _ in range(a.repeticoes)
        ]
        print(f"{len(tarefas)} chamada(s) do claude, modelo {a.model}, concorrência {a.concurrency}…")
        with ThreadPoolExecutor(max_workers=a.concurrency) as ex:
            rs: list[tuple[str, Resultado]] = list(
                ex.map(lambda t: (t[0], perguntar(t[1], claude, bracos[t[0]], a.model, neutra)), tarefas)
            )

    agora = datetime.now(timezone.utc)
    data = agora.strftime("%Y-%m-%d")
    linhas = [
        f"# Retrieval usage eval — {data}",
        "",
        f"Endpoint: stdio · model: {a.model} · {a.repeticoes} repetition(s) × {len(a.perguntas)} question(s) per arm",
        "",
        "| Arm | Calls | Answer correct | Answer warns of unstable retrieval | Warning leaks jargon |",
        "|---|---|---|---|---|",
    ]
    quebradas = 0
    for braco in bracos:
        doBraco = [r for b, r in rs if b == braco]
        validas = [r for r in doBraco if not r.error]
        quebradas += len(doBraco) - len(validas)
        certas = sum(1 for r in validas if r.tool_ok and not r.missing)
        avisam = [r for r in validas if AVISO.search(r.answer)]
        jargao = sum(1 for r in avisam if JARGAO.search(r.answer))
        linhas.append(
            f"| {braco} | {len(validas)} | {_taxa(certas, len(validas))} | {_taxa(len(avisam), len(validas))} "
            f"| {_taxa(jargao, len(avisam))} |"
        )
        print(
            f"  {braco}: certas {_taxa(certas, len(validas))} · avisam {_taxa(len(avisam), len(validas))}"
            f" · com jargão {_taxa(jargao, len(avisam))}"
        )
    linhas += ["", "## Answers", ""]
    for braco, r in rs:
        trecho = AVISO.search(r.answer)
        linhas += [
            f"### {braco} · {r.q.id}" + (" · warns" if trecho else ""),
            "",
            r.error or "",
            "````",
            r.answer[:1500],
            "````",
            "",
        ]
    arquivo = RESULTADOS / f"retrieval-{data}.md"
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text("\n".join(linhas), encoding="utf-8", newline="\n")
    print(f"relatório: {arquivo}")
    return 1 if quebradas else 0


if __name__ == "__main__":
    raise SystemExit(main())
