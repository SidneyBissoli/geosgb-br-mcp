"""O `server.json` (o que o MCP Registry publica) diz a mesma coisa que o servidor e a borda:
versão do pacote e do registro iguais à do pyproject, título, site e ícone do domínio, o remoto
servido pelo Worker, e a linha `mcp-name` no README que o registro procura no PyPI para provar
que o pacote é deste nome. Ao subir a versão: pyproject, worker/src/config.ts e este arquivo.
"""

from __future__ import annotations

import json
from pathlib import Path

from geosgb_mcp import __version__, protocol

RAIZ = Path(__file__).resolve().parents[1]
SJ = json.loads((RAIZ / "server.json").read_text(encoding="utf-8"))


def test_versao_do_registro_e_do_pacote_sao_a_do_pyproject():
    assert SJ["version"] == __version__
    assert [p["version"] for p in SJ["packages"]] == [__version__]


def test_identidade_e_a_do_servidor():
    assert SJ["title"] == protocol.TITLE
    assert SJ["websiteUrl"] == protocol.WEBSITE_URL
    assert SJ["icons"][0]["src"] == f"{protocol.WEBSITE_URL}/icon.png"
    assert SJ["remotes"] == [{"type": "streamable-http", "url": f"{protocol.WEBSITE_URL}/mcp"}]
    assert SJ["packages"][0]["identifier"] == "geosgb-mcp"


def test_descricao_cabe_no_limite_do_registro():
    assert len(SJ["description"]) <= 100


def test_readme_do_pypi_traz_o_mcp_name():
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    assert f"mcp-name: {SJ['name']}" in readme
