"""O servidor stdio de sempre, com o portal do SGB OSCILANDO: a 1ª tentativa de cada ida recebe 503.

Braço "oscilante" de `run_retrieval.py`. Nada no pacote muda: o invólucro troca o `httpx.AsyncClient`
que o cliente cria por um cujo transporte responde 503 na primeira vez que vê cada URL e repassa as
seguintes ao portal real. O cliente retenta (2 s), a 2ª tentativa traz o dado, e a resposta sai com
`provenance.retrieval = {requests: 1, attempts: 2, anomalies: [http_5xx×1], unstable: true}` e a linha
"Obtenção instável" no rodapé — exatamente o que um sucesso depois de uma oscilação real produz.

Uso (o `run_retrieval.py` faz isto sozinho): `python evals/servidor_oscilante.py`.
"""

from __future__ import annotations

from typing import Any

import httpx

from geosgb_mcp import client as client_module


class _TransporteOscilante(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self._real = httpx.AsyncHTTPTransport()
        self._vistas: set[str] = set()

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        chave = str(request.url)
        if chave not in self._vistas:
            self._vistas.add(chave)
            return httpx.Response(503, text="Service Unavailable", request=request)
        return await self._real.handle_async_request(request)

    async def aclose(self) -> None:
        await self._real.aclose()


_Real = httpx.AsyncClient


class _ClienteOscilante(_Real):
    # Um transporte por AsyncClient = um por chamada de tool (cada tool cria o seu GeoSGBClient).
    def __init__(self, **kw: Any) -> None:
        super().__init__(transport=_TransporteOscilante(), **kw)


def main() -> None:
    client_module.httpx.AsyncClient = _ClienteOscilante  # type: ignore[misc]
    from geosgb_mcp.server import mcp

    mcp.run()


if __name__ == "__main__":
    main()
