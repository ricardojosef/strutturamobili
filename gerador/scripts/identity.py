"""Motor de identidade visual: cores, contraste, fontes e tokens CSS.

Usado por build.py (gera css/tokens.css) e extract_identity.py (propõe a identidade).
Nada aqui é "tema fixo": tudo sai de poucas decisões da marca —
modo (claro/escuro), cor primária, cor secundária, neutro de fundo, fontes e estilo.
"""
import colorsys
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

# ----------------------------------------------------------------------------- cores

def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError(f"cor inválida: #{h}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(c))) for c in rgb)


def to_hls(h):
    r, g, b = (c / 255 for c in hex_to_rgb(h))
    return colorsys.rgb_to_hls(r, g, b)


def from_hls(hue, l, s):
    r, g, b = colorsys.hls_to_rgb(hue % 1, max(0, min(1, l)), max(0, min(1, s)))
    return rgb_to_hex((r * 255, g * 255, b * 255))


def luminance(h):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = hex_to_rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    """t=0 → a, t=1 → b"""
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def rgba(h, alpha):
    r, g, b = hex_to_rgb(h)
    return f"rgba({r}, {g}, {b}, {alpha})"


def ensure_contrast(color, against, ratio):
    """Ajusta só a luminosidade de `color` até atingir o contraste mínimo contra `against`."""
    if contrast(color, against) >= ratio:
        return color
    hue, l, s = to_hls(color)
    darker = luminance(against) > 0.18
    for _ in range(100):
        l = l - 0.01 if darker else l + 0.01
        c = from_hls(hue, l, s)
        if contrast(c, against) >= ratio or l <= 0 or l >= 1:
            return c
    return color


def is_dark(h):
    return luminance(h) < 0.18


def saturation(h):
    return to_hls(h)[2]


# ----------------------------------------------------------------------------- fontes
# Especificações testadas da API Google Fonts CSS2. Pedir peso/itálico que a família
# não tem faz a API responder 400 e NENHUMA fonte carrega — por isso o catálogo.
# cat: serif-elegante | serif-classica | serif-display | sans-geometrica | sans-humanista |
#      sans-neutra | sans-display | script
FONTS = {
    # serifas
    "Cormorant Garamond": ("ital,wght@0,400;0,500;0,600;0,700;1,400;1,500;1,600", "serif-elegante", True),
    "Cormorant": ("ital,wght@0,400;0,500;0,600;0,700;1,400;1,500", "serif-elegante", True),
    "Playfair Display": ("ital,wght@0,400;0,500;0,600;0,700;1,400;1,500", "serif-display", True),
    "Bodoni Moda": ("ital,wght@0,400;0,500;0,600;0,700;1,400;1,500", "serif-display", True),
    "DM Serif Display": ("ital@0;1", "serif-display", True),
    "Fraunces": ("ital,wght@0,400;0,500;0,600;0,700;1,400;1,500", "serif-display", True),
    "Lora": ("ital,wght@0,400;0,500;0,600;0,700;1,400;1,500", "serif-classica", True),
    "EB Garamond": ("ital,wght@0,400;0,500;0,600;0,700;1,400;1,500", "serif-classica", True),
    "Libre Baskerville": ("ital,wght@0,400;0,700;1,400", "serif-classica", True),
    "Crimson Pro": ("ital,wght@0,400;0,500;0,600;0,700;1,400;1,500", "serif-classica", True),
    "Prata": ("", "serif-display", False),
    "Gilda Display": ("", "serif-elegante", False),
    "Marcellus": ("", "serif-elegante", False),
    "Cinzel": ("wght@400;500;600;700", "serif-display", False),
    "Italiana": ("", "serif-elegante", False),
    "Tenor Sans": ("", "sans-humanista", False),
    # sans
    "Plus Jakarta Sans": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-geometrica", True),
    "Montserrat": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-geometrica", True),
    "Poppins": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-geometrica", True),
    "Outfit": ("wght@300;400;500;600;700", "sans-geometrica", False),
    "Urbanist": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-geometrica", True),
    "Jost": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-geometrica", True),
    "Josefin Sans": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-geometrica", True),
    "Raleway": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-geometrica", True),
    "Sora": ("wght@300;400;500;600;700", "sans-geometrica", False),
    "Red Hat Display": ("ital,wght@0,400;0,500;0,600;0,700;1,400", "sans-geometrica", True),
    "Manrope": ("wght@300;400;500;600;700", "sans-neutra", False),
    "Inter": ("wght@300;400;500;600;700", "sans-neutra", False),
    "Work Sans": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-neutra", True),
    "Rubik": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-neutra", True),
    "Open Sans": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-neutra", True),
    "Lato": ("ital,wght@0,300;0,400;0,700;1,400", "sans-humanista", True),
    "DM Sans": ("ital,wght@0,400;0,500;0,600;0,700;1,400", "sans-humanista", True),
    "Figtree": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-humanista", True),
    "Nunito Sans": ("ital,wght@0,300;0,400;0,500;0,600;0,700;1,400", "sans-humanista", True),
    "Nunito": ("ital,wght@0,400;0,500;0,600;0,700;1,400", "sans-humanista", True),
    "Quicksand": ("wght@400;500;600;700", "sans-humanista", False),
    "Syne": ("wght@400;500;600;700", "sans-display", False),
    # mono (rótulos/legendas técnicas)
    "JetBrains Mono": ("wght@400;500", "mono", False),
    "IBM Plex Mono": ("wght@400;500", "mono", False),
    # script (assinatura / destaque estilo caligrafia)
    "Pinyon Script": ("", "script", False),
    "Great Vibes": ("", "script", False),
    "Allura": ("", "script", False),
    "Parisienne": ("", "script", False),
    "Alex Brush": ("", "script", False),
    "Mrs Saint Delafield": ("", "script", False),
}

FALLBACK = {
    "script": "cursive",
    "sans": 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    "serif": 'Georgia, "Times New Roman", serif',
}


def font_stack(name):
    cat = FONTS.get(name, ("", "sans", False))[1]
    if cat == "mono":
        return f'"{name}", ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace'
    fb = FALLBACK["script"] if cat == "script" else FALLBACK["serif"] if cat.startswith("serif") else FALLBACK["sans"]
    return f'"{name}", {fb}'


def google_fonts_url(families, self_hosted=()):
    parts, warns = [], []
    for fam in dict.fromkeys(f for f in families if f and f not in self_hosted):
        spec = FONTS.get(fam)
        q = "family=" + urllib.parse.quote_plus(fam)
        if spec is None:
            warns.append(f'fonte "{fam}" fora do catálogo: carregando só o peso regular. '
                         f'Confira os pesos em fonts.google.com e adicione em FONTS (scripts/identity.py).')
        elif spec[0]:
            q += ":" + spec[0]
        parts.append(q)
    if not parts:
        return None, warns
    return "https://fonts.googleapis.com/css2?" + "&".join(parts) + "&display=swap", warns


def check_url(url, timeout=6):
    """True/False se conseguiu checar; None se sem rede."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        return False if e.code == 400 else None  # 400 = especificação inválida; 403/407 = proxy
    except Exception:  # noqa: BLE001 — sem rede / proxy
        return None


# ----------------------------------------------------------------------------- presets
PRESETS = json.loads((Path(__file__).resolve().parent.parent / "assets" / "presets.json").read_text(encoding="utf-8"))

DEFAULTS = {
    "modo": "light",
    "hero": "split",
    "cartoes": "solido",
    "destaque": "italico",
    "eyebrow": "icone",
    "raio": 20,
    "botoes": "pilula",
    "fontes": {"titulo": "Plus Jakarta Sans", "texto": "Plus Jakarta Sans", "destaque": "Cormorant Garamond", "script": "Pinyon Script"},
    "peso_titulo": 600,
}


def resolve(ident):
    """Mescla preset (opcional) + defaults + identidade do briefing."""
    ident = dict(ident or {})
    base = dict(DEFAULTS)
    if ident.get("preset"):
        if ident["preset"] not in PRESETS:
            raise SystemExit(f'preset desconhecido: {ident["preset"]} (use {", ".join(PRESETS)})')
        p = PRESETS[ident["preset"]]
        base.update({k: v for k, v in p.items() if k != "fontes"})
        base["fontes"] = {**base["fontes"], **p.get("fontes", {})}
    fontes = {**base["fontes"], **ident.get("fontes", {})}
    base.update({k: v for k, v in ident.items() if k != "fontes"})
    base["fontes"] = fontes
    if not base.get("cores", {}).get("primaria"):
        raise SystemExit("identidade.cores.primaria é obrigatória (ou use um preset)")
    return base


# ----------------------------------------------------------------------------- tokens

def derive(ident):
    """Recebe a identidade resolvida e devolve (tokens: dict, avisos: list)."""
    warns = []
    dark = ident["modo"] == "dark"
    c = ident.get("cores", {})
    p = c["primaria"]
    s = c.get("secundaria")
    hue, pl, ps = to_hls(p)
    tint = min(ps, 0.35)

    # Fundos
    if c.get("fundo"):
        bg = c["fundo"]
        if is_dark(bg) != dark:
            warns.append(f"cores.fundo {bg} não combina com modo '{ident['modo']}' — ajuste um dos dois")
        bh, bl, bs = to_hls(bg)
        step = 0.028 if dark else -0.03
        bg2, bg3 = from_hls(bh, bl + step, bs), from_hls(bh, bl + step * 2.2, bs)
    elif dark:
        bg, bg2, bg3 = from_hls(hue, 0.045, tint), from_hls(hue, 0.07, tint), from_hls(hue, 0.10, tint)
    else:
        bg, bg2, bg3 = from_hls(hue, 0.985, tint * 0.6), from_hls(hue, 0.955, tint * 0.6), from_hls(hue, 0.92, tint * 0.6)

    # Textos
    if dark:
        text = c.get("texto") or from_hls(hue, 0.94, 0.12)
        muted = mix(text, bg, 0.36)
        faint = mix(text, bg, 0.58)
    else:
        text = c.get("texto") or from_hls(hue, 0.13, min(ps, 0.3))
        muted = mix(text, bg, 0.30)
        faint = mix(text, bg, 0.52)
    text = ensure_contrast(text, bg, 12)
    muted = ensure_contrast(muted, bg, 5.0)
    faint = ensure_contrast(faint, bg, 3.0)
    line = mix(text, bg, 0.88)

    # Acento (botões): mantém a cor da marca e escolhe a cor do texto por contraste.
    accent = p
    white, ink = "#ffffff", from_hls(hue, 0.1, min(ps, 0.3))
    on = white if contrast(white, accent) >= contrast(ink, accent) else ink
    if contrast(on, accent) < 4.5:
        adj = ensure_contrast(accent, on, 4.5)
        warns.append(f"primária {p} com texto {on} tem contraste {contrast(on, p):.1f}:1 — botões usam {adj} (ajuste de luminosidade). "
                     "Para manter a cor exata, defina tokens.accent.")
        accent = adj
    # Botão precisa se destacar do fundo
    if contrast(accent, bg) < 1.6:
        warns.append(f"primária {p} quase some sobre o fundo {bg}: considere trocar primária/secundária ou o modo")

    # Destaque (palavra em itálico/cor nos títulos) — texto grande: mínimo 3:1
    em_base = s or (from_hls(hue, max(pl, 0.68), min(ps + 0.05, 0.6)) if dark else p)
    emphasis = ensure_contrast(em_base, bg, 3.2)
    accent2 = ensure_contrast(s or em_base, bg, 3.0)

    # Cor escura para hero com overlay (foto sob véu da marca)
    hero_dark = c.get("escuro") or from_hls(hue, 0.11, min(ps, 0.7))
    if not is_dark(hero_dark):
        hero_dark = from_hls(to_hls(hero_dark)[0], 0.11, to_hls(hero_dark)[2])
    # Botão sobre o hero escuro (overlay): se a primária some no véu, usa a secundária ou branco
    hero_btn = accent
    if contrast(accent, hero_dark) < 2.2:
        hero_btn = s if (s and contrast(s, hero_dark) >= 2.2) else "#ffffff"
    on_hero_btn = white if contrast(white, hero_btn) >= contrast(ink, hero_btn) else ink
    em_on_dark = ensure_contrast(s or from_hls(hue, 0.72, min(ps + 0.1, 0.7)), hero_dark, 3.5)

    # Superfícies
    style = ident["cartoes"]
    if style == "glass":
        if dark:
            surface = "linear-gradient(135deg, rgba(255,255,255,.075), rgba(255,255,255,.018))"
            border, blur = "rgba(255,255,255,.1)", "18px"
        else:
            surface, border, blur = "rgba(255,255,255,.62)", "rgba(255,255,255,.9)", "16px"
    elif style == "contorno":
        surface, border, blur = "transparent", mix(text, bg, 0.8), "0px"
    else:  # solido
        surface = bg3 if dark else (mix(bg, "#ffffff", 0.7))
        border, blur = line, "0px"
    shadow = "none" if style == "contorno" else (
        "0 30px 60px -30px rgba(0,0,0,.6)" if dark else f"0 18px 50px -22px {rgba(hero_dark, .28)}")

    r = int(ident.get("raio", 20))
    btn_r = {"pilula": "999px", "arredondado": f"{max(8, r // 2)}px", "reto": "2px"}.get(ident.get("botoes"), "999px")

    f = ident["fontes"]
    tokens = {
        "bg": bg, "bg-2": bg2, "bg-3": bg3,
        "text": text, "muted": muted, "faint": faint, "line": line,
        "accent": accent, "on-accent": on, "accent-2": accent2,
        "emphasis": emphasis, "emphasis-on-dark": em_on_dark,
        "hero-btn": hero_btn, "on-hero-btn": on_hero_btn,
        "icon-fg": emphasis, "icon-bg": mix(bg, accent, 0.22 if dark else 0.12),
        "hero-dark": hero_dark, "hero-dark-rgb": ", ".join(str(x) for x in hex_to_rgb(hero_dark)),
        "surface": surface, "surface-border": border, "blur": blur, "shadow": shadow,
        "radius": f"{r}px", "radius-sm": f"{max(4, round(r * 0.62))}px", "btn-radius": btn_r,
        "font-title": font_stack(f["titulo"]), "font-text": font_stack(f["texto"]),
        "font-emphasis": font_stack(f.get("destaque") or f["titulo"]),
        "font-script": font_stack(f.get("script") or "Pinyon Script"),
        "font-mono": font_stack(f.get("mono") or "JetBrains Mono"),
        "title-weight": str(ident.get("peso_titulo", 600)),
        "title-case": "uppercase" if ident.get("titulos_maiusculos") else "none",
        "title-tracking": ident.get("titulo_tracking", "-.02em"),
    }
    tokens.update(ident.get("tokens", {}))  # override manual, sempre vence

    # Itálico sintético fica feio
    dest = f.get("destaque") or f["titulo"]
    if ident.get("destaque") == "italico" and dest in FONTS and not FONTS[dest][2]:
        warns.append(f'"{dest}" não tem itálico: use destaque "cor"/"sublinhado" ou outra fonte de destaque')
    return tokens, warns


def tokens_css(tokens):
    lines = [f"  --{k}: {v};" for k, v in tokens.items()]
    return "/* Gerado por build.py a partir de briefing.identidade — não edite à mão. */\n:root {\n" + "\n".join(lines) + "\n}\n"


def report(tokens):
    """Resumo de contraste para o log do build."""
    t = tokens
    rows = [
        ("texto / fundo", t["text"], t["bg"], 7),
        ("texto secundário / fundo", t["muted"], t["bg"], 4.5),
        ("botão (texto / acento)", t["on-accent"], t["accent"], 4.5),
        ("destaque / fundo", t["emphasis"], t["bg"], 3),
        ("destaque / hero escuro", t["emphasis-on-dark"], t["hero-dark"], 3),
    ]
    out = []
    for name, a, b, need in rows:
        try:
            cr = contrast(a, b)
            out.append(f"  {'✓' if cr >= need else '!'} {name}: {cr:.1f}:1 (mín. {need})")
        except ValueError:
            out.append(f"  · {name}: (token manual, não verificado)")
    return "\n".join(out)
