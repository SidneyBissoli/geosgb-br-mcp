"""A borda (`worker/`, TypeScript) repete o que o servidor Python anuncia: versão, nome, título,
ferramentas e ícone. Estes valores alimentam a landing, o `/status` e o server card de reserva
(quando o contêiner dorme ou não responde). Daí este teste: ele lê o `worker/src` como texto e
compara com o servidor de verdade, para que uma versão nova ou uma tool nova não deixem a borda
anunciando a superfície antiga.
"""

from __future__ import annotations

import base64
import re
from pathlib import Path

from geosgb_mcp import __version__, protocol
from geosgb_mcp.server import mcp

WORKER = Path(__file__).resolve().parents[1] / "worker" / "src"
CONFIG = (WORKER / "config.ts").read_text(encoding="utf-8")


def _campo(nome: str) -> str:
    m = re.search(rf'^\s*{nome}: "([^"]*)",', CONFIG, flags=re.M)
    assert m, f"campo {nome} não encontrado em worker/src/config.ts"
    return m.group(1)


def test_versao_nome_e_titulo_da_borda_sao_os_do_servidor():
    assert _campo("version") == __version__, "suba a versão também em worker/src/config.ts"
    assert _campo("name") == mcp.name
    assert _campo("title") == protocol.TITLE


async def test_ferramentas_da_borda_sao_as_do_tools_list():
    bloco = CONFIG[CONFIG.index("export const TOOLS") :]
    bloco = bloco[: bloco.index("] as const")]
    borda = re.findall(r'\{ name: "([^"]+)", title: "([^"]+)" \}', bloco)
    servidor = [(t.name, t.title) for t in await mcp.list_tools()]
    assert sorted(borda) == sorted(servidor)


def test_icone_da_borda_e_o_do_pacote():
    icon_ts = (WORKER / "icon.ts").read_text(encoding="utf-8")
    m = re.search(r'ICON_PNG_BASE64 =\s*"([^"]+)"', icon_ts)
    assert m
    assert base64.b64decode(m.group(1)) == protocol.icon_bytes()


def test_site_do_servidor_e_o_dominio_da_borda():
    assert protocol.WEBSITE_URL == _campo("websiteUrl")
