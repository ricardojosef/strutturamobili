#!/usr/bin/env python3
"""Extrai a identidade visual de uma logo e/ou de imagens do Instagram e propõe o bloco
`identidade` do briefing.

Uso:
  python3 extract_identity.py --logo logo.png [--feed pasta_prints/] [--out site/img] [--json identidade.json]
  python3 extract_identity.py --feed pasta_prints/ --json identidade.json        (sem logo)

--logo  PNG/JPG/WEBP/SVG. Raster: recorta margens, remove fundo liso (se houver),
        salva <out>/logo.png e <out>/favicon.png (quadrado 256px).
--feed  prints do grid do perfil, capas dos destaques e posts gráficos (carrosséis com texto).
        Fotos de pessoas pesam menos (tons de pele são descontados).
Saída: paleta ranqueada, modo sugerido (claro/escuro), tom da logo e um JSON de identidade
       para colar no briefing. Fontes NÃO são detectadas aqui: olhe as imagens e escolha no
       catálogo (references/identidade-visual.md).
Requer: pillow, numpy
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("Requer: pip install pillow numpy")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identity as idt  # noqa: E402

EXTS = {".png", ".jpg", ".jpeg", ".webp"}


# ----------------------------------------------------------------------------- logo

def process_logo(path, out):
    out.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == ".svg":
        svg = path.read_text(encoding="utf-8", errors="ignore")
        cols = re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", svg)
        cols = [c for c in dict.fromkeys(c.lower() for c in cols)]
        shutil.copy(path, out / "logo.svg")
        png = None
        try:
            import cairosvg  # type: ignore
            cairosvg.svg2png(url=str(path), write_to=str(out / "logo.png"), output_width=1200)
            png = out / "logo.png"
        except Exception:  # noqa: BLE001
            print("  (cairosvg ausente: favicon não gerado; use o SVG direto)")
        info = {"arquivo": "img/logo.svg", "cores": [(c if len(c) == 7 else idt.rgb_to_hex(idt.hex_to_rgb(c)), 1.0) for c in cols]}
        if png:
            info.update(_raster_logo(Image.open(png), out, save=False))
        return info
    return _raster_logo(Image.open(path), out)


def _raster_logo(im, out, save=True):
    im = ImageOps.exif_transpose(im).convert("RGBA")
    a = np.asarray(im).astype(np.int16)
    removed = False
    if a[..., 3].min() > 250:  # sem transparência: tenta remover fundo liso
        corners = np.array([a[0, 0, :3], a[0, -1, :3], a[-1, 0, :3], a[-1, -1, :3]])
        if np.abs(corners - corners.mean(0)).max() < 18:
            bgc = corners.mean(0)
            dist = np.sqrt(((a[..., :3] - bgc) ** 2).sum(-1))
            alpha = np.clip((dist - 18) * 8, 0, 255)
            a[..., 3] = alpha
            removed = True
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    bbox = im.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    if bbox:
        im = im.crop(bbox)
    w, h = im.size
    if save:
        im.save(out / "logo.png")
    side = max(w, h)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(im, ((side - w) // 2, (side - h) // 2))
    sq.resize((256, 256), Image.LANCZOS).save(out / "favicon.png")

    px = np.asarray(im).reshape(-1, 4)
    px = px[px[:, 3] > 200][:, :3]
    cols = palette(px, 6) if len(px) else []
    lum = np.mean([idt.luminance(c) for c, _ in cols]) if cols else 0.5
    sat = max((idt.saturation(c) for c, _ in cols), default=0)
    tom = "colorido" if sat > 0.35 else ("escuro" if lum < 0.25 else "claro")
    return {
        "arquivo": "img/logo.png" if save else None, "favicon": "img/favicon.png",
        "proporcao": round(w / h, 2), "fundo_removido": removed, "tom": tom, "cores": cols,
    }


# ----------------------------------------------------------------------------- paleta

def palette(pixels, n=8, weights=None):
    """K-means simples em RGB. Retorna [(hex, peso_normalizado)] ordenado por peso."""
    px = np.asarray(pixels, dtype=np.float32)
    if len(px) > 60000:
        idx = np.random.default_rng(0).choice(len(px), 60000, replace=False)
        px = px[idx]
        weights = None if weights is None else np.asarray(weights)[idx]
    w = np.ones(len(px)) if weights is None else np.asarray(weights, dtype=np.float32)
    k = min(n, len(px))
    rng = np.random.default_rng(1)
    cent = px[rng.choice(len(px), k, replace=False)]
    for _ in range(18):
        d = ((px[:, None, :] - cent[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            m = lab == j
            if m.any():
                cent[j] = np.average(px[m], axis=0, weights=w[m])
    # "Encaixa" cada centróide na cor exata mais frequente do grupo (cores chapadas de logo/posts)
    for j in range(k):
        m = lab == j
        if m.sum() > 20:
            vals, cnt = np.unique(px[m].round().astype(np.int32), axis=0, return_counts=True)
            if cnt.max() / m.sum() > 0.15:
                cent[j] = vals[cnt.argmax()]
    tot = np.array([w[lab == j].sum() for j in range(k)])
    order = tot.argsort()[::-1]
    s = tot.sum() or 1
    return [(idt.rgb_to_hex(cent[j]), float(tot[j] / s)) for j in order if tot[j] > 0]


def skin_mask(rgb):
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    return (r > 95) & (g > 40) & (b > 20) & (r > g) & (r > b) & ((r - np.minimum(g, b)) > 15) & (np.abs(r - g) > 15)


def analyze_feed(folder):
    files = sorted(p for p in Path(folder).rglob("*") if p.suffix.lower() in EXTS)
    if not files:
        sys.exit(f"nenhuma imagem em {folder}")
    allpx, lums = [], []
    for p in files:
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        im.thumbnail((160, 160))
        a = np.asarray(im).reshape(-1, 3).astype(np.float32)
        allpx.append(a)
        lums.append(float((0.2126 * a[:, 0] + 0.7152 * a[:, 1] + 0.0722 * a[:, 2]).mean() / 255))
    px = np.concatenate(allpx)
    w = np.where(skin_mask(px), 0.25, 1.0)
    cols = palette(px, 10, w)
    return {"arquivos": len(files), "luminancia_media": round(float(np.mean(lums)), 2), "cores": cols}


# ----------------------------------------------------------------------------- proposta

def propose(logo, feed):
    cand = []
    if logo:
        cand += [(c, wt * 2.5, "logo") for c, wt in logo["cores"]]
    if feed:
        cand += [(c, wt, "feed") for c, wt in feed["cores"]]

    def chroma(c):
        _, l, s = idt.to_hls(c)
        return s * (1 - abs(l - 0.5) * 1.6)

    def is_neutral(c):
        _, l, _ = idt.to_hls(c)
        return l < 0.16 or l > 0.9 or chroma(c) < 0.12

    def group(items):
        out = []
        for c, wt, src in items:
            for g in out:
                if idt.contrast(c, g[0]) < 1.3 and abs(idt.to_hls(c)[0] - idt.to_hls(g[0])[0]) < 0.06:
                    g[1] += wt
                    g[2] = g[2] if g[2] == src else "logo+feed"
                    break
            else:
                out.append([c, wt, src])
        return sorted(out, key=lambda g: g[1], reverse=True)

    merged = group([x for x in cand if not is_neutral(x[0])])
    neutrals = group([(c, wt if src == "feed" else wt * 0.08, src) for c, wt, src in cand if is_neutral(c)])

    dark = (feed["luminancia_media"] < 0.32) if feed else (logo and logo["tom"] == "claro")
    primary = merged[0][0] if merged else (logo["cores"][0][0] if logo and logo["cores"] else "#4a5a7a")
    secondary = merged[1][0] if len(merged) > 1 else None
    fundo = None
    for c, _, _ in neutrals:
        if idt.is_dark(c) == bool(dark):
            fundo = c
            break

    ident = {
        "modo": "dark" if dark else "light",
        "cores": {"primaria": primary, **({"secundaria": secondary} if secondary else {}), **({"fundo": fundo} if fundo else {})},
        "hero": "split" if dark else "arco",
        "cartoes": "glass" if dark else "solido",
        "destaque": "italico",
        "eyebrow": "icone",
        "raio": 20,
        "botoes": "pilula",
        "fontes": {"titulo": "TODO", "texto": "TODO", "destaque": "TODO"},
    }
    if logo:
        ident["logo"] = {"principal": logo.get("arquivo") or "img/logo.png", "icone": logo.get("favicon"),
                         "tom": logo["tom"], "mostrar_nome": logo.get("proporcao", 1) < 1.8}
    return ident, merged, neutrals


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--logo")
    ap.add_argument("--feed")
    ap.add_argument("--out", default="site/img")
    ap.add_argument("--json")
    a = ap.parse_args()
    if not a.logo and not a.feed:
        ap.error("informe --logo e/ou --feed")

    logo = process_logo(Path(a.logo), Path(a.out)) if a.logo else None
    feed = analyze_feed(a.feed) if a.feed else None
    ident, brand, neutrals = propose(logo, feed)

    if logo:
        print(f"LOGO → tom {logo['tom']}, proporção {logo.get('proporcao')}:1"
              f"{', fundo removido (confira!)' if logo.get('fundo_removido') else ''}")
        print("  cores:", " ".join(c for c, _ in logo["cores"]))
    if feed:
        print(f"FEED → {feed['arquivos']} imagens, luminância média {feed['luminancia_media']} "
              f"({'escuro' if feed['luminancia_media'] < 0.32 else 'claro'})")
        print("  cores:", " ".join(f"{c}({w:.0%})" for c, w in feed["cores"]))
    print("\nCores de marca (ranqueadas):", " ".join(f"{c}[{s}]" for c, _, s in brand) or "—")
    print("Neutros:", " ".join(c for c, _, _ in neutrals[:4]) or "—")

    try:
        res = idt.resolve({**ident, "fontes": {"titulo": "Inter", "texto": "Inter", "destaque": "Inter"}})
        tokens, warns = idt.derive(res)
        print("\nContraste com a proposta:")
        print(idt.report(tokens))
        for w_ in warns:
            print("  ! " + w_)
    except SystemExit as e:
        print(e)

    out = json.dumps(ident, ensure_ascii=False, indent=2)
    print("\nPROPOSTA (revise antes de usar — principalmente fontes e qual cor é a primária):\n" + out)
    if a.json:
        Path(a.json).write_text(out, encoding="utf-8")
        print(f"\n✓ salvo em {a.json}")


if __name__ == "__main__":
    main()
