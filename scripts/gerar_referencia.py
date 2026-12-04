"""Gera `src/geosgb_mcp/data/reference.json` a partir do portal vivo.

A referência offline que o servidor publica como resource
(`geosgb://reference/substances`) e indexa no `search` do contrato Deep
Research: as substâncias e as províncias minerais da camada "Ocorrências
minerais", cada uma com o número de ocorrências em que aparece, e a data da
extração. Uma ida só (SUBSTANCIAS + PROVINCIA, sem geometria — a fonte não
pagina nem agrega um campo com várias substâncias separadas por vírgula).

Rodar de novo quando a fonte mudar (o contrato semanal vigia a camada):

    python scripts/gerar_referencia.py

O arquivo gerado é versionado: o servidor nunca vai à fonte para servi-lo.
"""

from __future__ import annotations

import asyncio
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from geosgb_mcp.client import GeoSGBClient  # noqa: E402
from geosgb_mcp.provenance import layer, layer_url, now_utc_iso  # noqa: E402

DESTINO = RAIZ / "src" / "geosgb_mcp" / "data" / "reference.json"


def _partes(valor: str | None) -> list[str]:
    """Mesma regra de `list_mineral_substances`: separa por vírgula, apara,
    descarta vazio e dedup dentro do registro."""
    if not valor:
        return []
    return sorted({s.strip() for s in valor.split(",") if s.strip()})


async def main() -> None:
    client = GeoSGBClient()
    try:
        resposta = await client.query(
            endpoint_key="ocorrencias",
            where="1=1",
            out_fields="SUBSTANCIAS,PROVINCIA",
            return_geometry=False,
        )
        extraido = now_utc_iso()
    finally:
        await client.close()

    features = resposta.get("features", [])
    substancias: Counter[str] = Counter()
    provincias: Counter[str] = Counter()
    for f in features:
        attrs = f.get("attributes", {})
        substancias.update(_partes(attrs.get("SUBSTANCIAS")))
        prov = (attrs.get("PROVINCIA") or "").strip()
        if prov:
            provincias[prov] += 1

    referencia = {
        "generated_at": extraido,
        "generator": "scripts/gerar_referencia.py",
        "source": {
            "layer": layer("ocorrencias").name,
            "endpoint": layer_url("ocorrencias"),
            "where": "1=1",
            "records_read": len(features),
        },
        "substances": [
            {"name": nome, "occurrences": n} for nome, n in sorted(substancias.items())
        ],
        "provinces": [
            {"name": nome, "occurrences": n} for nome, n in sorted(provincias.items())
        ],
    }
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(
        json.dumps(referencia, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        f"{len(features)} registros; {len(substancias)} substâncias; "
        f"{len(provincias)} províncias -> {DESTINO.relative_to(RAIZ)}"
    )


if __name__ == "__main__":
    asyncio.run(main())
