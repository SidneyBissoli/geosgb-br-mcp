"""Gera `src/geosgb_mcp/data/icon.png` — o ícone do servidor (512×512).

Pictograma chapado: um morro em corte, com camadas de rocha (estratos), e um
cristal acima — geologia e ocorrência mineral. Na paleta dos irmãos do
portfólio: fundo #083B6A, figura #30C5CC.

POR QUE NÃO É O EMBLEMA DO SGB. O emblema é marca de órgão público, e este
servidor não é afiliado ao Serviço Geológico do Brasil — a mesma linha dos
irmãos (o bcb usa uma cédula e não o logo do Banco Central; o ibge, o mapa e
não o logo do IBGE; o uis, livro e barras e não o emblema da UNESCO).

O PNG gerado é o ÚNICO lugar dos bytes: o servidor o lê do pacote e o declara
em `serverInfo.icons` como data URI (tests/test_surface.py confere dimensões e
tamanho). Para trocar o desenho, mude este script e rode de novo:

    uv run --with pillow python scripts/gerar_icone.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "src" / "geosgb_mcp" / "data" / "icon.png"

FUNDO = (0x08, 0x3B, 0x6A, 255)
FIGURA = (0x30, 0xC5, 0xCC, 255)
LADO = 512
ESCALA = 4  # desenha em 2048 e reduz: bordas suaves sem antialias manual


def main() -> None:
    n = LADO * ESCALA
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def p(x: float, y: float) -> tuple[float, float]:
        return (x * ESCALA, y * ESCALA)

    # Fundo: quadrado de cantos arredondados.
    d.rounded_rectangle([p(0, 0), p(LADO, LADO)], radius=96 * ESCALA, fill=FUNDO)

    # Morro em corte: trapézio da base até o cume, fatiado em 4 estratos por
    # faixas de fundo (as "juntas" entre as camadas).
    base_y, topo_y = 432, 196
    esq, dir_ = 72, 440
    cume_esq, cume_dir = 212, 300
    d.polygon([p(esq, base_y), p(cume_esq, topo_y), p(cume_dir, topo_y), p(dir_, base_y)], fill=FIGURA)
    junta = 14
    for y in (255, 315, 375):
        d.rectangle([p(0, y - junta / 2), p(LADO, y + junta / 2)], fill=FUNDO)
    # Reaplica o contorno externo do fundo (as juntas não podem vazar o canto).
    mascara = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mascara).rounded_rectangle([p(0, 0), p(LADO, LADO)], radius=96 * ESCALA, fill=255)
    img.putalpha(mascara)

    # Cristal: losango alongado com uma faceta, acima do cume.
    cx, cy = 256, 112
    d = ImageDraw.Draw(img)
    d.polygon([p(cx, cy - 64), p(cx + 40, cy), p(cx, cy + 52), p(cx - 40, cy)], fill=FIGURA)
    d.line([p(cx - 40, cy), p(cx + 40, cy)], fill=FUNDO, width=8 * ESCALA)
    d.line([p(cx, cy - 64), p(cx, cy + 52)], fill=FUNDO, width=6 * ESCALA)

    img = img.resize((LADO, LADO), Image.LANCZOS)
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    img.save(DESTINO, format="PNG", optimize=True)
    print(f"{DESTINO.relative_to(RAIZ)}: {DESTINO.stat().st_size} bytes")


if __name__ == "__main__":
    main()
