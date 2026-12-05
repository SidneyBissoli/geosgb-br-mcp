"""Cliente HTTP para ArcGIS REST API do Serviço Geológico do Brasil.

Ponto único de rede do servidor: toda tentativa e toda anomalia superada passam
pelo coletor (`ColetorDeIdas`). A medição é do CONSTRUTOR, não do usuário — o
dado que chega depois de uma repetição é o mesmo —, então ela não entra na
resposta da tool (decisão do dono, 04/12/2026; contrato 2.0 do
@sbissoli/mcp-provenance): ao fechar, o cliente grava UMA linha no logger
`geosgb_mcp.obtencao` (no contêiner, vai ao log da Cloudflare).
"""

import asyncio
import json
import logging
from typing import Any

import httpx

from .constants import BASE_URL as _BASE_URL, DEFAULT_TIMEOUT, ENDPOINTS as _ENDPOINTS


class SourceError(RuntimeError):
    """A origem respondeu, mas não com dado: envelope de erro do ArcGIS ou
    corpo fora da forma depois de todas as tentativas."""


class CorpoMalformado(ValueError):
    """Resposta 2xx que não é um objeto JSON (página HTML, JSON truncado)."""


# Vocabulário FECHADO de anomalias do portfólio (`RetrievalAnomalyKindSchema` do
# @sbissoli/mcp-provenance, `ORDEM_DAS_ANOMALIAS` do @sbissoli/mcp-telemetry).

LOG_OBTENCAO = logging.getLogger("geosgb_mcp.obtencao")
ANOMALY_KINDS = ("timeout", "network", "http_4xx", "http_5xx", "rate_limited", "malformed_body")

# O que é da origem e pode passar na tentativa seguinte. 4xx é do pedido: não se repete.
REPETIVEIS = frozenset({"timeout", "network", "http_5xx", "rate_limited", "malformed_body"})


def _classe_do_codigo(codigo: Any) -> str:
    """Classe da anomalia por código HTTP (do status ou do envelope do ArcGIS)."""
    if codigo == 429:
        return "rate_limited"
    if isinstance(codigo, int) and codigo >= 500:
        return "http_5xx"
    return "http_4xx"


def _corpo_json(response: httpx.Response) -> dict[str, Any]:
    try:
        corpo = response.json()
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        tipo = response.headers.get("content-type", "sem content-type")
        raise CorpoMalformado(f"corpo não é JSON ({tipo})") from e
    if not isinstance(corpo, dict):
        raise CorpoMalformado(f"corpo JSON não é objeto ({type(corpo).__name__})")
    return corpo


class ColetorDeIdas:
    """Conta idas, tentativas e anomalias de UM cliente (= uma chamada de tool)."""

    def __init__(self) -> None:
        self.requests = 0
        self.attempts = 0
        self.anomalias: dict[str, int] = {}

    def nova_ida(self) -> None:
        self.requests += 1

    def tentativa(self) -> None:
        self.attempts += 1

    def anomalia(self, classe: str) -> None:
        assert classe in ANOMALY_KINDS, classe
        self.anomalias[classe] = self.anomalias.get(classe, 0) + 1

    def bloco(self) -> dict[str, Any] | None:
        """Forma canônica do contrato: chaves em ordem fixa, anomalias somadas
        por classe na ordem do vocabulário, `unstable` derivado."""
        if self.requests == 0:
            return None
        anomalies = [
            {"kind": k, "count": self.anomalias[k]} for k in ANOMALY_KINDS if k in self.anomalias
        ]
        return {
            "requests": self.requests,
            "attempts": self.attempts,
            "anomalies": anomalies,
            "unstable": self.attempts > self.requests or bool(anomalies),
        }


class GeoSGBClient:
    """Cliente para ArcGIS REST API do SGB.

    BASE_URL e ENDPOINTS vivem em constants.py (fonte única da verdade);
    aqui são apenas aliases de classe para conveniência dos chamadores.
    """

    BASE_URL = _BASE_URL

    ENDPOINTS = _ENDPOINTS

    def __init__(
        self,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = 3,
        retry_delay: float = 2.0,
    ):
        """
        Inicializa o cliente.

        Args:
            timeout: Timeout em segundos para requisições (constants.DEFAULT_TIMEOUT)
            max_retries: Número máximo de tentativas em caso de erro
            retry_delay: Delay em segundos entre tentativas
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self._client: httpx.AsyncClient | None = None
        self._coletor = ColetorDeIdas()

    async def _get_client(self) -> httpx.AsyncClient:
        """Retorna o cliente HTTP, criando-o se necessário."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    def retrieval(self) -> dict[str, Any] | None:
        """A medição de obtenção desta chamada, na forma canônica do portfólio.

        Medição real das idas deste cliente — e cada chamada de tool cria o seu
        cliente, então é a medição da CHAMADA. `None` quando não houve ida
        (nada medido), nunca um `{requests: 1, attempts: 1}` inventado.
        """
        return self._coletor.bloco()

    async def _request_with_retry(
        self, url: str, params: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Executa UMA ida à origem, com retry, e devolve o corpo JSON.

        É o ponto único de rede do servidor: toda tentativa e toda anomalia
        superada passam pelo coletor (`retrieval()`). Repete o que é da
        origem e pode passar: 5xx, 429, timeout, falha de rede e corpo fora da
        forma (HTML com 200, JSON inválido). O portal ArcGIS responde erro com
        HTTP 200 e corpo `{"error": {"code": ...}}` (medido em 2026-12-04): o
        código do envelope decide a classe — até 0.9.1 esse corpo passava como
        sucesso e a tool dizia "0 resultados".

        Args:
            url: URL da requisição
            params: Parâmetros da query

        Returns:
            O corpo JSON (objeto) da resposta

        Raises:
            httpx.HTTPStatusError: HTTP 4xx, ou 5xx/429 em todas as tentativas
            httpx.TimeoutException, httpx.TransportError: idem, de rede
            SourceError: envelope de erro do ArcGIS, ou corpo fora da forma
                em todas as tentativas
        """
        client = await self._get_client()
        self._coletor.nova_ida()

        for attempt in range(self.max_retries):
            self._coletor.tentativa()
            ultima = attempt == self.max_retries - 1
            try:
                response = await client.get(url, params=params)
                response.raise_for_status()
                corpo = _corpo_json(response)
                erro = corpo.get("error")
                if isinstance(erro, dict):
                    codigo = erro.get("code")
                    classe = _classe_do_codigo(codigo)
                    self._coletor.anomalia(classe)
                    if classe in REPETIVEIS and not ultima:
                        await asyncio.sleep(self.retry_delay * (attempt + 1))
                        continue
                    raise SourceError(
                        f"o portal do SGB recusou a consulta (código {codigo}: "
                        f"{erro.get('message') or 'sem mensagem'})"
                    )
                return corpo
            except httpx.HTTPStatusError as e:
                classe = _classe_do_codigo(e.response.status_code)
                self._coletor.anomalia(classe)
                if classe in REPETIVEIS and not ultima:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                    continue
                raise
            except CorpoMalformado as e:
                self._coletor.anomalia("malformed_body")
                if not ultima:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                    continue
                raise SourceError(f"o portal do SGB respondeu fora da forma: {e}") from e
            except (httpx.TimeoutException, httpx.TransportError) as e:
                self._coletor.anomalia(
                    "timeout" if isinstance(e, httpx.TimeoutException) else "network"
                )
                if not ultima:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                    continue
                raise

        raise RuntimeError("Erro inesperado no retry")

    async def query(
        self,
        endpoint_key: str,
        where: str = "1=1",
        out_fields: str = "*",
        return_geometry: bool = True,
        geometry: tuple[float, float, float, float] | None = None,
        return_count_only: bool = False,
        f: str = "json",
        point: tuple[float, float] | None = None,
    ) -> dict[str, Any]:
        """
        Executa query na ArcGIS REST API.

        Args:
            endpoint_key: Chave do endpoint (ex: "ocorrencias", "afloramentos")
            where: Cláusula SQL WHERE
            out_fields: Campos a retornar ("*" para todos)
            return_geometry: Se True, inclui geometria na resposta
            geometry: Bounding box (xmin, ymin, xmax, ymax) em WGS84
            return_count_only: Se True, retorna apenas contagem
            f: Formato de saída (json, geojson, pjson)
            point: Ponto (lon, lat) em WGS84 — recorte por
                `esriGeometryPoint` (desde 0.7.0, para a camada de polígonos
                de litoestratigrafia: "que unidade está sob este ponto").
                Exclusivo com `geometry`; quem chama garante isso.

        Returns:
            Dicionário com a resposta da API

        Note:
            A API do SGB não suporta paginação (resultOffset/resultRecordCount).
            O limite de registros é aplicado no lado do cliente.

            A chave "litoestratigrafia_estados" aponta para a RAIZ do serviço
            (uma camada por estado, ids instáveis) e NÃO pode ser usada aqui
            diretamente — resolva a camada via ?f=json antes (ver constants.py).
        """
        endpoint = self.ENDPOINTS.get(endpoint_key)
        if not endpoint:
            raise ValueError(f"Endpoint desconhecido: {endpoint_key}")

        url = f"{self.BASE_URL}{endpoint}/query"

        params: dict[str, Any] = {
            "where": where,
            "f": f,
        }

        if return_count_only:
            params["returnCountOnly"] = "true"
        else:
            params["outFields"] = out_fields
            params["returnGeometry"] = str(return_geometry).lower()
            params["outSR"] = "4326"

        if geometry and point:
            raise ValueError("query(): `geometry` (envelope) e `point` são exclusivos")

        if geometry:
            xmin, ymin, xmax, ymax = geometry
            params["geometry"] = f"{xmin},{ymin},{xmax},{ymax}"
            params["geometryType"] = "esriGeometryEnvelope"
            params["spatialRel"] = "esriSpatialRelIntersects"
            params["inSR"] = "4326"
        elif point:
            lon, lat = point
            params["geometry"] = f"{lon},{lat}"
            params["geometryType"] = "esriGeometryPoint"
            params["spatialRel"] = "esriSpatialRelIntersects"
            params["inSR"] = "4326"

        return await self._request_with_retry(url, params)

    async def get_count(self, endpoint_key: str, where: str = "1=1") -> int:
        """
        Retorna contagem total de registros.

        Args:
            endpoint_key: Chave do endpoint
            where: Cláusula SQL WHERE

        Returns:
            Número total de registros
        """
        result = await self.query(
            endpoint_key=endpoint_key, where=where, return_count_only=True
        )
        return result.get("count", 0)

    async def close(self) -> None:
        """Fecha o cliente HTTP e entrega a medição da chamada à telemetria."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
        registrar_obtencao(self.retrieval())


def colunas_de_obtencao(r: dict[str, Any] | None) -> dict[str, Any]:
    """Porte de `colunasDeObtencao` (@sbissoli/mcp-telemetry 0.2.0): as mesmas três
    colunas que os servidores TypeScript gravam (`anomalias`, `idas`, `tentativas`)."""
    if not r:
        return {"anomalias": "", "idas": 0, "tentativas": 0}
    anomalias = ",".join(f"{a['kind']}:{a['count']}" for a in r["anomalies"])
    return {"anomalias": anomalias, "idas": r["requests"], "tentativas": r["attempts"]}


def registrar_obtencao(r: dict[str, Any] | None) -> None:
    """Uma linha JSON por chamada que foi à origem. Nunca lança: telemetria não
    derruba resposta. Chamada sem ida (cache) não grava nada."""
    if not r:
        return
    try:
        LOG_OBTENCAO.info(json.dumps({"evento": "obtencao", **colunas_de_obtencao(r)}, ensure_ascii=False))
    except Exception:  # noqa: BLE001
        pass
