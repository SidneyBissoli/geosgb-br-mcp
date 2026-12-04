"""Avaliação de respostas (camada 4b): uma pergunta por tool, feita a um modelo real pelo `claude -p`,
julgada pelos fatos que a resposta final tem de trazer e por a tool certa ter sido chamada
(`run_answers.py`, na assinatura do Claude).

Todo fato foi lido no portal do SGB em 04/12/2026 (os mesmos valores que a tabela de casos de
`tests/support/tool_cases.py` confere). As perguntas pedem números e nomes que um modelo não sabe de
memória, para que a tool tenha de ser chamada.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class AnswerQuestion:
    id: str
    # A tool que a pergunta exercita; `also_ok` = outras cuja chamada também conta.
    tool: str
    question: str
    must_match: tuple[re.Pattern[str], ...]
    also_ok: tuple[str, ...] = ()
    must_not_match: tuple[re.Pattern[str], ...] = field(default=())


def _r(p: str) -> re.Pattern[str]:
    return re.compile(p, re.IGNORECASE)


ANSWER_QUESTIONS: list[AnswerQuestion] = [
    AnswerQuestion(
        "a-search_mineral_occurrences",
        "search_mineral_occurrences",
        "Quantas ocorrências de ouro o cadastro de ocorrências minerais do Serviço Geológico do Brasil registra em Minas Gerais?",
        (_r(r"1[.\s]?058"),),
    ),
    AnswerQuestion(
        "a-search_rare_earth_occurrences",
        "search_rare_earth_occurrences",
        "Pelo cadastro do Serviço Geológico do Brasil, quantas ocorrências de elementos terras raras (contando só pela substância, sem rochas hospedeiras) existem no Brasil?",
        (_r(r"\b74\b"),),
    ),
    AnswerQuestion(
        "a-get_occurrence_details",
        "get_occurrence_details",
        "Quais são as rochas hospedeiras e encaixantes da ocorrência mineral 40362 do Serviço Geológico do Brasil, e em que município ela fica?",
        (_r(r"komati"), _r(r"gnaisse"), _r(r"Passos")),
        also_ok=("fetch",),
    ),
    AnswerQuestion(
        "a-list_mineral_substances",
        "list_mineral_substances",
        "Quantas substâncias minerais distintas o banco de ocorrências minerais do Serviço Geológico do Brasil cadastra?",
        (_r(r"\b185\b"),),
    ),
    AnswerQuestion(
        "a-get_geological_outcrops",
        "get_geological_outcrops",
        "Quantos afloramentos geológicos o Serviço Geológico do Brasil cadastra no município de Santa Bárbara, em Minas Gerais?",
        (_r(r"1[.\s]?333"),),
    ),
    AnswerQuestion(
        "a-get_lithology_by_area",
        "get_lithology_by_area",
        "No mapa geológico do Brasil 1:1.000.000 do SGB, que unidade geológica está sob o ponto de latitude -19,9208 e longitude -43,9378, e de que idade ela é?",
        (_r(r"Complexo Belo Horizonte"), _r(r"arqueano|2[.\s]?500|3[.\s]?200")),
    ),
    AnswerQuestion(
        "a-search",
        "search",
        "Use a ferramenta search do GeoSGB para procurar 'terras raras' e me dê o id do documento encontrado.",
        (re.compile(r"subst:Terras raras"),),
    ),
    AnswerQuestion(
        "a-fetch",
        "fetch",
        "Abra com a ferramenta fetch o documento subst:Lítio do GeoSGB: em quantas ocorrências o lítio aparece?",
        (_r(r"\b75\b"),),
    ),
]
