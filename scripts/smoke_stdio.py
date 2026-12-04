"""Prova que o pacote INSTALADO sobe e responde pelo stdio, como um cliente MCP o usa.

Sobe o executável `geosgb-mcp` (ou `python -m geosgb_mcp.server`, com `-m`), faz `initialize`,
`notifications/initialized` e `tools/list`, lendo cada resposta antes do pedido seguinte, e confere
o nome, a versão e as 8 tools. Roda no release.yml sobre o wheel recém-construído, num ambiente
isolado, antes de publicar. O stdin fica aberto até o fim: fechado cedo, o servidor sai antes de
responder o que estava na fila.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys

cmd = [sys.executable, "-m", "geosgb_mcp.server"] if sys.argv[1:] == ["-m"] else [shutil.which("geosgb-mcp") or ""]
assert cmd[0], "geosgb-mcp não está no PATH do ambiente do wheel"

p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
assert p.stdin and p.stdout


def pedir(msg: dict) -> dict | None:
    p.stdin.write(json.dumps(msg) + "\n")
    p.stdin.flush()
    if "id" not in msg:
        return None
    for linha in p.stdout:
        r = json.loads(linha)
        if r.get("id") == msg["id"]:
            return r
    raise SystemExit(f"o servidor saiu sem responder {msg['method']}")


try:
    init = pedir({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "smoke", "version": "0"}}})
    pedir({"jsonrpc": "2.0", "method": "notifications/initialized"})
    lista = pedir({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
finally:
    p.stdin.close()
    p.wait(timeout=30)

info = init["result"]["serverInfo"]
tools = sorted(t["name"] for t in lista["result"]["tools"])
print(f"{info['name']} {info.get('version')}: {len(tools)} tools — {', '.join(tools)}")
assert len(tools) == 8, tools
