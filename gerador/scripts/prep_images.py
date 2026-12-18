#!/usr/bin/env python3
"""Otimiza fotos para o site e sugere paleta.

Uso: python3 prep_images.py <pasta_entrada> <pasta_saida_img> [--max 1800]
- Corrige orientação EXIF, remove metadados (inclui GPS), converte para WebP (q=82).
- Mantém o nome do arquivo (slug), ex.: "Foto Hero.JPG" -> "foto-hero.webp".
- Gera também "<nome>-m.webp" (crop vertical 4:5, 900px) para usar como hero mobile.
- Imprime cores dominantes de cada foto e uma sugestão de accent.
Requer: Pillow (pip install pillow)
"""
import colorsys
import re
import sys
import unicodedata
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("Falta Pillow: pip install pillow")

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff"}


def slug(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "img"


def palette(img, n=5):
    small = img.convert("RGB").resize((120, 120))
    q = small.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: n * 3]
    counts = sorted(q.getcolors(), reverse=True)
    out = []
    for cnt, idx in counts:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        out.append(("#%02x%02x%02x" % (r, g, b), cnt))
    return out


def accent_from(colors):
    """Escolhe a cor mais saturada com luminosidade média como sugestão de acento."""
    best, score = None, -1
    for hexc, cnt in colors:
        r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        sc = s * (1 - abs(l - .45) * 2) * (cnt ** .3)
        if sc > score:
            best, score = hexc, sc
    return best


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    mx = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 1800
    dst.mkdir(parents=True, exist_ok=True)
    allc = []
    files = sorted(p for p in src.rglob("*") if p.suffix.lower() in EXTS)
    if not files:
        sys.exit(f"Nenhuma imagem em {src}")
    for p in files:
        try:
            im = Image.open(p)
        except Exception as e:  # noqa: BLE001
            print(f"  ! ignorado {p.name}: {e}")
            continue
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        name = slug(p.stem)
        big = im.copy()
        big.thumbnail((mx, mx), Image.LANCZOS)
        big.save(dst / f"{name}.webp", "WEBP", quality=82, method=6)
        mob = ImageOps.fit(im, (900, 1125), Image.LANCZOS, centering=(0.5, 0.3))
        mob.save(dst / f"{name}-m.webp", "WEBP", quality=80, method=6)
        cols = palette(im)
        allc += cols
        orient = "retrato" if h > w * 1.1 else ("paisagem" if w > h * 1.1 else "quadrada")
        print(f"✓ {p.name} → {name}.webp ({big.size[0]}x{big.size[1]}, {orient}) | cores: {' '.join(c for c, _ in cols)}")
    print("\nPara a identidade visual completa (logo + feed) use extract_identity.py.")


if __name__ == "__main__":
    main()
