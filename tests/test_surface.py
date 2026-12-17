"""Superfície MCP completa (Sessão 4 do ROADMAP, 0.8.0).

Prende, sem rede, o que fechou os achados do `mcpscore` medidos contra o
stdio em 2026-12-03 (0.7.0: 122/143) e os itens da sessão: anotações e título
em toda tool, descrição em todo parâmetro e em todo campo de topo da saída,
identidade do `serverInfo` (com o ícone), cursor desconhecido recusado com
-32602, `server/discover` com as revisões legadas, `listChanged`, as duas
resources offline, `search`/`fetch` e os canais 2 e 3 da proveniência.

A auditoria em si (`uvx mcpscore --stdio ...`) não roda aqui: é rede e
dependência externa. Ela é a prova da sessão; isto é o que impede regressão.
"""

from __future__ import annotations

import json
import re
import struct
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from geosgb_mcp import __version__, deep_research, protocol
from geosgb_mcp import server as server_module
from geosgb_mcp.constants import REE_SEARCH_TERMS
from geosgb_mcp.envelope import META_ATTRIBUTION, META_PROVENANCE
from mcp import Client
from mcp.shared.exceptions import MCPError
from mcp_types import DiscoverResult, ServerCapabilities
from mcp_types.version import SUPPORTED_PROTOCOL_VERSIONS

RAIZ = Path(__file__).resolve().parents[1]


def conectar() -> Client:
    return Client(server_module.mcp)


# --- Tools: título, anotações, descrições ------------------------------------


async def test_toda_tool_tem_titulo_e_anotacoes_de_leitura():
    async with conectar() as cliente:
        tools = (await cliente.list_tools()).tools
    assert len(tools) == 8
    for t in tools:
        assert t.title and t.title.strip(), f"{t.name}: sem título"
        a = t.annotations
        assert a is not None, f"{t.name}: sem anotações"
        assert a.read_only_hint is True and a.destructive_hint is False, t.name
        assert a.idempotent_hint is True, t.name
        # O Claude Connectors Directory lê o título em annotations.title (política 5E).
        assert a.title == t.title, f"{t.name}: annotations.title diferente do title"
        # Só `search` não toca a fonte: lê a referência do pacote.
        assert a.open_world_hint is (t.name != "search"), t.name


async def test_todo_parametro_tem_descricao_no_esquema():
    async with conectar() as cliente:
        tools = (await cliente.list_tools()).tools
    sem = [
        f"{t.name}.{nome}"
        for t in tools
        for nome, prop in t.input_schema.get("properties", {}).items()
        if not str(prop.get("description", "")).strip()
    ]
    assert not sem, f"parâmetros sem descrição: {sem}"


async def test_todo_campo_de_topo_da_saida_tem_descricao():
    """O percurso da regra `tools_output_properties_documented`: `properties`
    do topo (ela não segue `$ref`, `anyOf` nem `items`)."""
    async with conectar() as cliente:
        tools = (await cliente.list_tools()).tools
    sem = [
        f"{t.name}.{nome}"
        for t in tools
        for nome, prop in (t.output_schema or {}).get("properties", {}).items()
        if not str(prop.get("description", "")).strip()
    ]
    assert not sem, f"campos de saída sem descrição: {sem}"


# --- Identidade -------------------------------------------------------------


def _png_dimensoes(dados: bytes) -> tuple[int, int]:
    assert dados[:8] == b"\x89PNG\r\n\x1a\n", "não é PNG"
    return struct.unpack(">II", dados[16:24])


async def test_server_info_completo_e_versao_igual_a_do_pyproject():
    # Regex, não tomllib: o CI roda 3.10, e tomllib é 3.11+.
    m = re.search(
        r'^version = "([^"]+)"',
        (RAIZ / "pyproject.toml").read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert m and __version__ == m.group(1)
    async with conectar() as cliente:
        info = cliente.server_info
    assert info is not None
    assert info.name == "geosgb"
    assert info.version == __version__
    assert info.title == protocol.TITLE
    assert info.website_url == protocol.WEBSITE_URL
    assert info.icons and info.icons[0].mime_type == "image/png"
    assert info.icons[0].src.startswith("data:image/png;base64,")


def test_icone_512_e_enxuto():
    dados = protocol.icon_bytes()
    assert _png_dimensoes(dados) == (512, 512)
    # Vai inteiro, em base64, em todo `initialize`: teto para não inchar o handshake.
    assert len(dados) < 40_000, len(dados)


# --- Cursor, discover, listChanged -----------------------------------------


async def test_nenhuma_lista_tem_segunda_pagina():
    """A premissa da recusa de cursor: o servidor nunca emite `nextCursor`."""
    async with conectar() as cliente:
        for resposta in (
            await cliente.list_tools(),
            await cliente.list_resources(),
            await cliente.list_resource_templates(),
            await cliente.list_prompts(),
        ):
            assert resposta.next_cursor is None


@pytest.mark.parametrize(
    "metodo",
    ["list_tools", "list_resources", "list_resource_templates", "list_prompts"],
)
async def test_cursor_desconhecido_e_recusado_com_invalid_params(metodo: str):
    async with conectar() as cliente:
        with pytest.raises(MCPError) as erro:
            await getattr(cliente, metodo)(cursor="inventado", cache_mode="bypass")
    assert erro.value.error.code == -32602
    assert "cursor" in erro.value.error.message


def test_lista_de_metodos_paginaveis_cobre_os_servidos():
    assert set(protocol.PAGINATED_LIST_METHODS) == {
        "tools/list",
        "resources/list",
        "resources/templates/list",
        "prompts/list",
    }


async def test_discover_anuncia_as_revisoes_legadas():
    original = DiscoverResult(
        supported_versions=["2026-07-28"], capabilities=ServerCapabilities()
    )

    async def proximo(_ctx: Any) -> DiscoverResult:
        return original

    ctx = SimpleNamespace(method="server/discover")
    resultado = await protocol.announce_all_versions(ctx, proximo)  # type: ignore[arg-type]
    assert set(resultado.supported_versions) == set(SUPPORTED_PROTOCOL_VERSIONS)
    assert "2025-11-25" in resultado.supported_versions
    assert resultado.supported_versions == sorted(
        resultado.supported_versions, reverse=True
    )

    outro = SimpleNamespace(method="tools/list")
    assert await protocol.announce_all_versions(outro, proximo) is original  # type: ignore[arg-type]


async def test_list_changed_declarado_nas_tres_listas():
    async with conectar() as cliente:
        caps = cliente.server_capabilities
    opcoes = server_module.mcp._lowlevel_server.create_initialization_options()
    for c in (caps, opcoes.capabilities):
        assert c.tools is not None and c.tools.list_changed is True
        assert c.resources is not None and c.resources.list_changed is True
        assert c.prompts is not None and c.prompts.list_changed is True


# --- Resources offline -------------------------------------------------------


async def test_resources_guia_e_referencia():
    async with conectar() as cliente:
        uris = {str(r.uri) for r in (await cliente.list_resources()).resources}
        assert uris == {"geosgb://guide", "geosgb://reference/substances"}
        guia = (await cliente.read_resource("geosgb://guide")).contents[0].text
        ref = json.loads(
            (await cliente.read_resource("geosgb://reference/substances"))
            .contents[0]
            .text
        )
    assert guia.startswith("# Guia do geosgb-br-mcp")
    for nome in [t.name for t in server_module.mcp._tool_manager.list_tools()]:
        assert f"`{nome}`" in guia, f"guia não cita {nome}"
    assert len(ref["substances"]) == 185
    assert len(ref["provinces"]) == 9
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", ref["generated_at"])
    assert ref["source"]["records_read"] == 36484


def _substancias() -> set[str]:
    return {s["name"] for s in deep_research.reference()["substances"]}


# Contraexemplos citados DE PROPÓSITO ("sem o acento, zero achados"): a grafia
# errada é a lição. Qualquer outra citação tem de existir na fonte.
CONTRAEXEMPLOS = {"Niobio", "Cerio"}


async def test_toda_substancia_citada_existe_na_referencia():
    """Roadmap, Sessão 4: o teste confere que cada substância citada existe na
    lista gerada. "Citada" = entre aspas, em qualquer texto que o cliente lê
    (instructions, descrições de tool e de parâmetro, o guia), e que casa com
    uma substância da fonte ignorando acento e caixa. Foi assim que o exemplo
    `"Litio", "Niobio"` do parâmetro substance (grafias que a fonte responde
    com zero) apareceu e saiu na 0.8.0."""
    substancias = _substancias()
    por_forma = {deep_research.normalize_text(s): s for s in substancias}
    async with conectar() as cliente:
        textos = [cliente.instructions or ""]
        for t in (await cliente.list_tools()).tools:
            textos.append(t.description or "")
            textos.append(json.dumps(t.input_schema, ensure_ascii=False))
    textos.append(deep_research.guide_text())

    erradas: set[str] = set()
    citadas: set[str] = set()
    for texto in textos:
        for citacao in re.findall(r'(?:\\"|"|“)([^"\\“”]{2,40})(?:\\"|"|”)', texto):
            forma = deep_research.normalize_text(citacao)
            if forma in por_forma and citacao not in CONTRAEXEMPLOS:
                citadas.add(citacao)
                if citacao != por_forma[forma]:
                    erradas.add(f"{citacao} (a fonte grava {por_forma[forma]})")
    assert not erradas, (
        f"substâncias citadas com grafia que a fonte não tem: {sorted(erradas)}"
    )
    assert {"Ouro", "Lítio", "Nióbio", "Terras raras"} <= citadas


def test_termos_de_terras_raras_que_a_fonte_tem_hoje():
    """Os termos com achado medido em 2026-09-17 (constants) seguem existindo."""
    substancias = _substancias()
    for termo in ("Terras raras", "Cério", "Lantânio", "Ítrio", "Neodímio"):
        assert termo in REE_SEARCH_TERMS
        assert any(termo in s for s in substancias), termo


# --- search / fetch ----------------------------------------------------------


def test_search_ranqueia_ignorando_acento_e_caixa():
    assert deep_research.search("NIOBIO")[0]["id"] == "subst:Nióbio"
    assert deep_research.search("província borborema")[0]["id"] == "prov:Borborema"
    assert deep_research.search("terras raras")[0]["id"] == "subst:Terras raras"
    assert deep_research.search("de o a") == []
    assert len(deep_research.search("mineral")) == deep_research.DEFAULT_LIMIT


async def test_search_nao_vai_a_fonte(monkeypatch):
    import httpx

    class Proibido(httpx.AsyncClient):
        def __init__(self, **_: Any) -> None:
            raise AssertionError("search foi à fonte")

    monkeypatch.setattr(httpx, "AsyncClient", Proibido)
    async with conectar() as cliente:
        r = await cliente.call_tool("search", {"query": "ouro"})
    assert not r.is_error
    assert r.structured_content["results"][0]["id"] == "subst:Ouro"


async def test_fetch_de_substancia_e_provincia_e_offline_e_cita_a_consulta(monkeypatch):
    import httpx

    class Proibido(httpx.AsyncClient):
        def __init__(self, **_: Any) -> None:
            raise AssertionError("fetch offline foi à fonte")

    monkeypatch.setattr(httpx, "AsyncClient", Proibido)
    async with conectar() as cliente:
        subst = await cliente.call_tool("fetch", {"id": "subst:Ouro"})
        prov = await cliente.call_tool("fetch", {"id": "prov:Borborema"})
    for r, where in (
        (subst, "SUBSTANCIAS LIKE '%Ouro%'"),
        (prov, "PROVINCIA = 'Borborema'"),
    ):
        assert not r.is_error, r.content[0].text
        doc = r.structured_content
        assert doc["provenance"]["dimension_key"]["where"] == where
        assert doc["url"] == doc["provenance"]["source_url"]
        assert doc["text"].startswith("# ")
        assert json.loads(r.content[0].text)["id"] == doc["id"]


@pytest.mark.parametrize("doc_id", ["subst:Inexistente", "occ:abc", "ouro", "occ:"])
async def test_fetch_de_id_desconhecido_e_erro_declarado(doc_id: str):
    async with conectar() as cliente:
        r = await cliente.call_tool("fetch", {"id": doc_id})
    assert r.is_error
    assert "não encontrado" in r.content[0].text


# --- Canais 2 e 3 da proveniência ---------------------------------------------


async def test_meta_e_rodape_nas_tools_de_dado(monkeypatch):
    """Canal 2 (`_meta` namespaced) e canal 3 (rodapé no 2º bloco de texto),
    numa tool de dado — `list_mineral_substances` com a fonte falsa."""
    import httpx

    corpo = {"features": [{"attributes": {"SUBSTANCIAS": "Ouro, Prata"}}]}
    transporte = httpx.MockTransport(lambda req: httpx.Response(200, json=corpo))
    Real = httpx.AsyncClient

    class Falso(Real):
        def __init__(self, **kw: Any) -> None:
            super().__init__(transport=transporte, **kw)

    monkeypatch.setattr(httpx, "AsyncClient", Falso)
    from geosgb_mcp.tools import occurrences

    occurrences._substances_cache.clear()
    async with conectar() as cliente:
        r = await cliente.call_tool("list_mineral_substances", {})
    occurrences._substances_cache.clear()

    assert not r.is_error
    prov = r.structured_content["provenance"]
    assert r.meta is not None
    assert r.meta[META_PROVENANCE] == prov
    assert r.meta[META_ATTRIBUTION] == r.structured_content["attribution"]
    assert len(r.content) == 2
    rodape = r.content[1].text
    linhas = rodape.split("\n")
    assert linhas[0] == "---"
    assert linhas[1].startswith(
        "Fonte: Serviço Geológico do Brasil (SGB/CPRM) — GeoSGB · "
    )
    assert prov["source_url"] in linhas[1]
    assert re.search(
        r"extraído em \d{2}/\d{2}/\d{4} às \d{2}:\d{2} \(UTC\)$", linhas[1]
    )
    assert linhas[2].startswith("Licença: Serviço Geológico do Brasil - SGB - CPRM")
    assert (
        linhas[-1]
        == "A referência completa desta informação pode ser solicitada nesta própria conversa."
    )


async def test_deep_research_tem_um_bloco_de_texto_so():
    """O parser do ChatGPT lê `content[0].text` como o objeto: sem rodapé."""
    async with conectar() as cliente:
        r = await cliente.call_tool("search", {"query": "ouro"})
    assert len(r.content) == 1
    assert set(json.loads(r.content[0].text)) == {"results"}
    assert r.meta is not None and META_PROVENANCE in r.meta


def test_pacote_inclui_os_dados():
    """`data/` vai no wheel (hatch leva tudo sob o pacote): o servidor instalado
    por `uvx` precisa achar o ícone, o guia e a referência."""
    from importlib.resources import files

    pasta = files("geosgb_mcp").joinpath("data")
    for nome in ("icon.png", "guide.md", "reference.json"):
        assert pasta.joinpath(nome).is_file(), nome
