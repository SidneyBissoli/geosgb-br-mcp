"""Gravação e reprodução das idas ao portal (port de `gravacao.ts` do `@sbissoli/mcp-tool-tests`).

A costura: toda ida ao portal sai de um `httpx.AsyncClient` criado por `GeoSGBClient` na hora da
chamada, lendo `httpx.AsyncClient` do módulo — a mesma costura que `test_output_contract.py` usa para a
fonte falsa. Trocar a classe por uma subclasse com um transport nosso basta, sem tocar no código de
produção. Nos irmãos TypeScript a costura é o `globalThis.fetch`.

De cada ida se guarda: método, URL completa (com a query, que é onde mora o WHERE), corpo do pedido
(quando houver), status, `content-type` e o corpo da resposta — JSON quando interpreta, texto quando
não. Cabeçalhos de pedido nunca são gravados. A reprodução casa método + URL + corpo (fila por chave),
falha com a URL quando o pedido não foi gravado — a tool passou a perguntar outra coisa à fonte — e
devolve as idas gravadas que ninguém consumiu.
"""

from __future__ import annotations

import gzip
import json
from collections import defaultdict, deque
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import httpx

# Gravação acima disto vai comprimida (`<caso>.json.gz`), como nos irmãos.
LIMITE_SEM_COMPRESSAO = 64 * 1024

Interacao = dict[str, Any]
Gravacao = dict[str, Any]


def ler_gravacao(base: Path) -> Gravacao | None:
    """A gravação de `<base>.json` ou `<base>.json.gz`, ou None."""
    cru = base.with_name(base.name + ".json")
    gz = base.with_name(base.name + ".json.gz")
    if cru.exists():
        return json.loads(cru.read_text(encoding="utf-8"))
    if gz.exists():
        return json.loads(gzip.decompress(gz.read_bytes()).decode("utf-8"))
    return None


def escrever_gravacao(base: Path, g: Gravacao) -> Path:
    """Grava em `.json` ou `.json.gz` conforme o tamanho; apaga o outro formato; devolve o caminho."""
    cru = base.with_name(base.name + ".json")
    gz = base.with_name(base.name + ".json.gz")
    texto = json.dumps(g, ensure_ascii=False, indent=2) + "\n"
    if len(texto.encode("utf-8")) <= LIMITE_SEM_COMPRESSAO:
        cru.write_text(texto, encoding="utf-8", newline="\n")
        gz.unlink(missing_ok=True)
        return cru
    # mtime=0: o mesmo conteúdo dá os mesmos bytes, e o diff do git só acusa mudança real.
    gz.write_bytes(gzip.compress((json.dumps(g, ensure_ascii=False) + "\n").encode("utf-8"), 9, mtime=0))
    cru.unlink(missing_ok=True)
    return gz


def _corpo_pedido(request: httpx.Request) -> str | None:
    corpo = request.content.decode("utf-8", errors="replace") if request.content else ""
    return corpo or None


def _chave(metodo: str, url: str, corpo: str | None) -> str:
    return f"{metodo} {url}" + (f" {corpo}" if corpo is not None else "")


class _TransportGravador(httpx.AsyncBaseTransport):
    """Responde pela rede real e guarda cada ida."""

    def __init__(self, interacoes: list[Interacao], falhas: list[str]) -> None:
        self._real = httpx.AsyncHTTPTransport()
        self._interacoes = interacoes
        self._falhas = falhas

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        try:
            resp = await self._real.handle_async_request(request)
        except httpx.TransportError as exc:
            # Fonte fora (conexão, tempo): não vira ida gravada; a camada ao vivo a lê aqui.
            self._falhas.append(f"{type(exc).__name__}: {request.url.host}")
            raise
        if resp.status_code >= 500:
            self._falhas.append(f"HTTP {resp.status_code}: {request.url.host}")
        corpo = await resp.aread()
        texto = corpo.decode(resp.encoding or "utf-8", errors="replace")
        interacao: Interacao = {"metodo": request.method, "url": str(request.url)}
        pedido = _corpo_pedido(request)
        if pedido is not None:
            interacao["corpoPedido"] = pedido
        interacao["status"] = resp.status_code
        if ct := resp.headers.get("content-type"):
            interacao["contentType"] = ct
        try:
            interacao["json"] = json.loads(texto)
        except ValueError:
            interacao["texto"] = texto
        self._interacoes.append(interacao)
        # `aread` já descomprimiu: repassar content-encoding/length faria o httpx descomprimir de novo.
        headers = [(k, v) for k, v in resp.headers.multi_items() if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")]
        return httpx.Response(resp.status_code, headers=headers, content=corpo, request=request)

    async def aclose(self) -> None:
        await self._real.aclose()


class _TransportReprodutor(httpx.AsyncBaseTransport):
    """Responde só pelo que foi gravado; pedido sem gravação é erro de conexão, com a chave."""

    def __init__(self, fila: dict[str, deque[Interacao]], nao_gravados: list[str]) -> None:
        self._fila = fila
        self._nao_gravados = nao_gravados

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        k = _chave(request.method, str(request.url), _corpo_pedido(request))
        fila = self._fila.get(k)
        if not fila:
            self._nao_gravados.append(k)
            raise httpx.ConnectError(f"pedido sem gravação — {k}", request=request)
        i = fila.popleft()
        corpo = json.dumps(i["json"], ensure_ascii=False) if "json" in i else i.get("texto", "")
        headers = {"content-type": i["contentType"]} if i.get("contentType") else {}
        return httpx.Response(i["status"], headers=headers, content=corpo.encode("utf-8"), request=request)


def _instalar(monkeypatch: Any, transport_de: Any) -> None:
    real = httpx.AsyncClient

    class AsyncClientCosturado(real):  # type: ignore[misc, valid-type]
        def __init__(self, *a: Any, **kw: Any) -> None:
            kw["transport"] = transport_de()
            super().__init__(*a, **kw)

    monkeypatch.setattr(httpx, "AsyncClient", AsyncClientCosturado)


class Reproducao:
    """O estado de uma reprodução: o que sobrou sem consumir e o que foi pedido sem gravação."""

    def __init__(self, interacoes: list[Interacao]) -> None:
        self.fila: dict[str, deque[Interacao]] = defaultdict(deque)
        for i in interacoes:
            self.fila[_chave(i["metodo"], i["url"], i.get("corpoPedido"))].append(i)
        self.nao_gravados: list[str] = []

    def pendentes(self) -> list[str]:
        return [k for k, v in self.fila.items() for _ in v]


class Sessao:
    """O que uma gravação viu: as idas e as falhas de rede (conexão, tempo, 5xx)."""

    def __init__(self) -> None:
        self.interacoes: list[Interacao] = []
        self.falhas: list[str] = []


@contextmanager
def gravar(monkeypatch: Any) -> Iterator[Sessao]:
    """Liga a gravação: a rede real responde, e cada ida fica em `.interacoes`."""
    g = Sessao()
    _instalar(monkeypatch, lambda: _TransportGravador(g.interacoes, g.falhas))
    yield g


@contextmanager
def reproduzir(monkeypatch: Any, interacoes: list[Interacao]) -> Iterator[Reproducao]:
    """Liga a reprodução: cada pedido é atendido pela ida gravada de mesmo método + URL + corpo."""
    r = Reproducao(interacoes)
    _instalar(monkeypatch, lambda: _TransportReprodutor(r.fila, r.nao_gravados))
    yield r
