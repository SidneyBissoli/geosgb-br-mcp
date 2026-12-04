"""`lhm.plugin.json` (a ficha do LobeHub) é o que o gerador produziria agora: mesmas tools do
`tools/list`, mesma versão do pacote, mesmo título do server.json. Defasado = rodar
`python scripts/gen_lhm_manifest.py` e publicar de novo com `lhm plugin update`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from gen_lhm_manifest import manifesto  # noqa: E402


async def test_manifesto_do_lobehub_esta_em_dia():
    gravado = json.loads((RAIZ / "lhm.plugin.json").read_text(encoding="utf-8"))
    assert gravado == json.loads(json.dumps(await manifesto(), ensure_ascii=False)), (
        "lhm.plugin.json defasado: python scripts/gen_lhm_manifest.py"
    )
