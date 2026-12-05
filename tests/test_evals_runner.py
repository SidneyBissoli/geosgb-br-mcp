"""O executor da 4b (`evals/run_answers.py`) é código nosso, não do pacote comum: o parser do
stream-json, o juiz e o relatório têm teste offline, para que um juiz quebrado não pareça "8/8".
"""

from __future__ import annotations

import json

from evals.answers import ANSWER_QUESTIONS
from evals.run_answers import Resultado, escrever_relatorio, julgar, ler_stream, linhas_do_relatorio

Q = next(q for q in ANSWER_QUESTIONS if q.id == "a-get_occurrence_details")


def _stream(*msgs: dict) -> str:
    return "\n".join(json.dumps(m) for m in msgs) + "\nlixo que não é JSON\n"


def test_ler_stream_pega_so_as_tools_do_servidor_e_a_resposta():
    s = _stream(
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "mcp__geosgb__fetch"},
            {"type": "tool_use", "name": "mcp__outro__fetch"},
            {"type": "text", "text": "pensando"},
        ]}},
        {"type": "result", "result": "Komatiíto e gnaisse, em Passos.", "is_error": False},
    )  # fmt: skip
    assert ler_stream(s) == ("Komatiíto e gnaisse, em Passos.", ["fetch"], "")
    assert ler_stream(_stream({"type": "result", "result": "boom", "is_error": True}))[2].startswith("claude -p terminou com erro")


def test_juiz_exige_tool_e_todos_os_fatos():
    certo = julgar(Resultado(Q, answer="Komatiíto; encaixante gnaisse; Passos/MG", tools_called=["fetch"]))
    assert certo.passou  # `fetch` está em also_ok
    sem_tool = julgar(Resultado(Q, answer=certo.answer, tools_called=["search"]))
    assert not sem_tool.passou and not sem_tool.tool_ok
    sem_fato = julgar(Resultado(Q, answer="Komatiíto em Passos", tools_called=["get_occurrence_details"]))
    assert not sem_fato.passou and sem_fato.missing == ["gnaisse"]


def test_relatorio_escapa_a_tabela_e_acrescenta_rodada_parcial(tmp_path):
    falha = julgar(Resultado(Q, answer="a | b ```x```", tools_called=[]))
    linhas = linhas_do_relatorio([falha], "2026-12-04", "sonnet")
    assert "0/1 passed" in linhas[2]
    assert "````" in linhas and "a | b ```x```" in linhas
    arq = tmp_path / "answers.md"
    escrever_relatorio(arq, linhas, [], "10:00")
    escrever_relatorio(arq, linhas, [Q.id], "11:00")
    texto = arq.read_text(encoding="utf-8")
    assert texto.count("# Answer eval") == 2 and f"11:00 UTC (partial: {Q.id})" in texto


async def test_selecao_troca_para_auto_quando_o_modelo_recusa_o_forcado():
    """Sonnet 5.5/Opus 5.5 devolvem 400 a tool_choice any: a rodada segue em auto, sem gastar retry."""
    import httpx

    from evals.queries import FIXTURES
    from evals.run_selection import MAX_TOKENS, prever

    vistos: list[dict] = []

    def responder(req: httpx.Request) -> httpx.Response:
        corpo = json.loads(req.content)
        vistos.append(corpo)
        if corpo["tool_choice"]["type"] != "auto":
            msg = 'tool_choice: type "tool" and "any" are not supported for this model.'
            return httpx.Response(400, json={"type": "error", "error": {"type": "invalid_request_error", "message": msg}})
        return httpx.Response(200, json={"content": [{"type": "tool_use", "name": "search"}]})

    estado = {"escolha": "any"}
    async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as http:
        assert await prever(http, FIXTURES[0], [], "m", "k", estado) == "search"
        assert await prever(http, FIXTURES[1], [], "m", "k", estado) == "search"
    assert estado["escolha"] == "auto"
    assert [c["tool_choice"]["type"] for c in vistos] == ["any", "auto", "auto"]
    assert all(c["max_tokens"] == MAX_TOKENS >= 16000 for c in vistos)
