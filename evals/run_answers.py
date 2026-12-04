"""Camada 4b: faz cada pergunta de `answers.py` a um modelo real pelo `claude -p` e julga a resposta.

Port do `runAnswerEval` do `@sbissoli/mcp-evals` 0.4.0, com UMA diferença: os irmãos apontam o `claude`
para o servidor hospedado (HTTP); este servidor é stdio, e o `claude` o sobe sozinho a partir de
`python -m geosgb_mcp.server` com o Python deste venv — nada a hospedar, e testa o código da árvore.

Uso (da raiz do repositório, com o `claude` logado na assinatura):

    python -m evals.run_answers [--model sonnet] [--concurrency 3] [--only a-search a-fetch]

O mais é como nos irmãos: o filho roda SEM `ANTHROPIC_API_KEY`/`ANTHROPIC_AUTH_TOKEN` (a rodada é da
assinatura, nunca da API paga), sem os conectores do claude.ai, só com as tools `mcp__geosgb__*` e
nenhuma embutida, numa pasta temporária neutra; julgamento = a tool certa foi chamada, todo `must_match`
casa e nenhum `must_not_match` casa. Relatório em `evals/results/answers-<data>.md`; rodada parcial
(`--only`) ACRESCENTA ao relatório do dia em vez de apagá-lo. Saída 1 se alguma pergunta falhar.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .answers import ANSWER_QUESTIONS, AnswerQuestion

SERVIDOR = "geosgb"
PREFIXO = f"mcp__{SERVIDOR}__"
TEMPO_LIMITE_S = 300
RESULTADOS = Path(__file__).resolve().parent / "results"


@dataclass
class Resultado:
    q: AnswerQuestion
    answer: str = ""
    tools_called: list[str] = field(default_factory=list)
    error: str = ""
    tool_ok: bool = False
    missing: list[str] = field(default_factory=list)
    forbidden: list[str] = field(default_factory=list)

    @property
    def passou(self) -> bool:
        return not self.error and self.tool_ok and not self.missing and not self.forbidden


def ler_stream(stdout: str) -> tuple[str, list[str], str]:
    """Do `--output-format stream-json`: a resposta final, as tools do servidor chamadas e o erro."""
    resposta, tools, erro = "", [], ""
    for linha in stdout.splitlines():
        try:
            m = json.loads(linha)
        except ValueError:
            continue
        if m.get("type") == "assistant":
            for b in (m.get("message") or {}).get("content") or []:
                if b.get("type") == "tool_use" and str(b.get("name", "")).startswith(PREFIXO):
                    tools.append(b["name"][len(PREFIXO):])
        elif m.get("type") == "result":
            resposta = str(m.get("result") or "")
            if m.get("is_error"):
                erro = f"claude -p terminou com erro: {resposta[:200]}"
    return resposta, tools, erro


def julgar(r: Resultado) -> Resultado:
    r.tool_ok = any(t in (r.q.tool, *r.q.also_ok) for t in r.tools_called)
    r.missing = [p.pattern for p in r.q.must_match if not p.search(r.answer)]
    r.forbidden = [p.pattern for p in r.q.must_not_match if p.search(r.answer)]
    return r


def perguntar(q: AnswerQuestion, claude: str, mcp_config: Path, model: str, cwd: str) -> Resultado:
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    env["ENABLE_CLAUDEAI_MCP_SERVERS"] = "false"
    cmd = [
        claude, "-p", q.question,
        "--restricted", "--strict-mcp-config", "--mcp-config", str(mcp_config),
        "--allowedTools", f"{PREFIXO}*", "--tools", "",
        "--model", model, "--output-format", "stream-json", "--verbose",
    ]  # fmt: skip
    r = Resultado(q)
    try:
        p = subprocess.run(
            cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", timeout=TEMPO_LIMITE_S
        )
    except subprocess.TimeoutExpired:
        r.error = f"sem resposta em {TEMPO_LIMITE_S} s"
        return r
    r.answer, r.tools_called, r.error = ler_stream(p.stdout)
    if not r.answer and not r.error:
        r.error = f"claude -p saiu {p.returncode} sem resposta: {p.stderr.strip()[:200]}"
    return julgar(r)


def linhas_do_relatorio(rs: list[Resultado], data: str, model: str) -> list[str]:
    falhas = [r for r in rs if not r.passou]

    def problema(r: Resultado) -> str:
        partes = [
            r.error,
            "" if r.tool_ok else f"expected {' or '.join((r.q.tool, *r.q.also_ok))}",
            f"missing {' '.join(r.missing)}" if r.missing else "",
            f"forbidden {' '.join(r.forbidden)}" if r.forbidden else "",
        ]
        # A barra invertida antes do pipe, para a célula não quebrar a tabela.
        return "; ".join(p for p in partes if p).replace("\\", "\\\\").replace("|", "\\|")

    return [
        f"# Answer eval — {data}",
        "",
        f"Endpoint: stdio `python -m geosgb_mcp.server` · model: {model} · {len(rs) - len(falhas)}/{len(rs)} passed",
        "",
        "| Question | Result | Tools called | Problem |",
        "|---|---|---|---|",
        *(f"| {r.q.id} | {'pass' if r.passou else '**FAIL**'} | {', '.join(r.tools_called)} | {problema(r)} |" for r in rs),
        "",
        # Cerca de quatro crases: a resposta do modelo pode ter blocos de ``` dentro.
        *(linha for r in falhas for linha in (f"## {r.q.id}", "", f"> {r.q.question}", "", "````", r.answer[:3000], "````", "")),
    ]


def escrever_relatorio(arquivo: Path, linhas: list[str], only: list[str], hora: str) -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    if only and arquivo.exists():
        linhas = [f"{linhas[0]} {hora} UTC (partial: {' '.join(only)})", *linhas[1:]]
        with arquivo.open("a", encoding="utf-8", newline="\n") as f:
            f.write("\n\n---\n\n" + "\n".join(linhas))
    else:
        arquivo.write_text("\n".join(linhas), encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--only", nargs="*", default=[])
    a = ap.parse_args(argv)

    claude = shutil.which("claude")
    if not claude:
        print("claude (Claude Code CLI) não está no PATH — a 4b roda pelo CLI logado na assinatura.", file=sys.stderr)
        return 2
    perguntas = [q for q in ANSWER_QUESTIONS if not a.only or q.id in a.only]
    desconhecidas = set(a.only) - {q.id for q in ANSWER_QUESTIONS}
    if desconhecidas:
        print(f"--only com id desconhecido: {sorted(desconhecidas)}", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="geosgb-answers-") as neutra:
        mcp_config = Path(neutra) / "mcp.json"
        servidor = {"type": "stdio", "command": sys.executable, "args": ["-m", "geosgb_mcp.server"], "env": {"PYTHONUTF8": "1"}}
        mcp_config.write_text(json.dumps({"mcpServers": {SERVIDOR: servidor}}), encoding="utf-8")
        print(f"{len(perguntas)} pergunta(s), modelo {a.model}, concorrência {a.concurrency}…")
        with ThreadPoolExecutor(max_workers=a.concurrency) as ex:
            rs = list(ex.map(lambda q: perguntar(q, claude, mcp_config, a.model, neutra), perguntas))

    agora = datetime.now(timezone.utc)
    data = agora.strftime("%Y-%m-%d")
    for r in rs:
        print(f"  {'pass' if r.passou else 'FAIL'}  {r.q.id}  [{', '.join(r.tools_called)}]")
    arquivo = RESULTADOS / f"answers-{data}.md"
    escrever_relatorio(arquivo, linhas_do_relatorio(rs, data, a.model), a.only, agora.strftime("%H:%M"))
    print(f"{sum(r.passou for r in rs)}/{len(rs)} passaram — {arquivo}")
    return 0 if all(r.passou for r in rs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
