#!/usr/bin/env python3
"""Gera o site a partir do briefing.

Uso: python3 build.py <briefing.json> <pasta_saida>
Requer: jinja2  (pip install jinja2)
As imagens referenciadas no briefing (ex.: img/hero.webp) devem existir em <pasta_saida>/img/.
"""
import datetime
import json
import re
import shutil
import sys
import unicodedata
import urllib.parse
from pathlib import Path

try:
    from jinja2 import Environment, FileSystemLoader, StrictUndefined, Undefined
except ImportError:
    sys.exit("Falta jinja2: pip install jinja2")

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import identity as idt  # noqa: E402
TPL = SKILL / "assets" / "template"

# Ícones de traço (24x24), estilo Lucide.
ICONS = {
    "heart": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "sparkle": '<path d="M12 3l1.9 5.8L20 10.7l-6.1 1.9L12 18.5l-1.9-5.9L4 10.7l6.1-1.9Z"/><path d="M19 3v4M21 5h-4"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "tooth": '<path d="M12 5.5C10.5 4 8.6 3 6.8 3.4 4.2 4 3 6.6 3.5 9.3c.4 2.2 1.4 3.6 1.9 5.6.6 2.6.6 6.1 2.4 6.1 1.7 0 1.7-3.7 2.6-5.6.4-.9.9-1.4 1.6-1.4s1.2.5 1.6 1.4c.9 1.9.9 5.6 2.6 5.6 1.8 0 1.8-3.5 2.4-6.1.5-2 1.5-3.4 1.9-5.6.5-2.7-.7-5.3-3.3-5.9C15.4 3 13.5 4 12 5.5Z"/>',
    "stethoscope": '<path d="M11 2v2M5 2v2M5 3H4a2 2 0 0 0-2 2v4a6 6 0 0 0 12 0V5a2 2 0 0 0-2-2h-1"/><path d="M8 15a6 6 0 0 0 12 0v-3"/><circle cx="20" cy="10" r="2"/>',
    "user": '<circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/>',
    "pin": '<path d="M20 10c0 4.99-5.54 10.19-7.4 11.8a1 1 0 0 1-1.2 0C9.54 20.19 4 14.99 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    "chat": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "star": '<path d="M11.5 2.3a.53.53 0 0 1 .95 0l2.31 4.68a2.1 2.1 0 0 0 1.6 1.16l5.16.76a.53.53 0 0 1 .3.9l-3.74 3.64a2.1 2.1 0 0 0-.6 1.88l.88 5.14a.53.53 0 0 1-.77.56l-4.6-2.43a2.1 2.1 0 0 0-1.97 0L6.4 21.01a.53.53 0 0 1-.77-.56l.88-5.13a2.1 2.1 0 0 0-.6-1.88L2.16 9.8a.53.53 0 0 1 .3-.9l5.16-.76a2.1 2.1 0 0 0 1.6-1.16z"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "arrow": '<path d="M5 12h14M12 5l7 7-7 7"/>',
    "bone": '<path d="M17 10c.7-.7 1.69 0 2.5 0a2.5 2.5 0 1 0 0-5 .5.5 0 0 1-.5-.5 2.5 2.5 0 1 0-5 0c0 .81.7 1.8 0 2.5l-7 7c-.7.7-1.69 0-2.5 0a2.5 2.5 0 0 0 0 5c.28 0 .5.22.5.5a2.5 2.5 0 1 0 5 0c0-.81-.7-1.8 0-2.5Z"/>',
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "baby": '<path d="M9 12h.01M15 12h.01M10 16c.5.3 1.2.5 2 .5s1.5-.2 2-.5"/><path d="M19 6.3a9 9 0 0 1 1.8 3.9 2 2 0 0 1 0 3.6 9 9 0 0 1-17.6 0 2 2 0 0 1 0-3.6A9 9 0 0 1 12 3c2 0 3.5 1.1 3.5 2.5s-.9 2.5-2 2.5c-.8 0-1.5-.4-1.5-1"/>',
    "eye": '<path d="M2.06 12.35a1 1 0 0 1 0-.7 10.75 10.75 0 0 1 19.88 0 1 1 0 0 1 0 .7 10.75 10.75 0 0 1-19.88 0"/><circle cx="12" cy="12" r="3"/>',
    "brain": '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z"/><path d="M12 5v13"/>',
    "smile": '<circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01"/>',
    "moon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
    "ruler": '<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.41 2.41 0 0 1 0-3.4l2.6-2.6a2.41 2.41 0 0 1 3.4 0Z"/><path d="m14.5 12.5 2-2M11.5 9.5l2-2M8.5 6.5l2-2M17.5 15.5l2-2"/>',
    "factory": '<path d="M2 20a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8l-7 5V8l-7 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"/><path d="M17 18h1M12 18h1M7 18h1"/>',
    "layers": '<path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
    "package": '<path d="M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z"/><path d="M12 22V12M3.3 7l8.7 5 8.7-5"/>',
    "pencil": '<path d="M21.17 6.81a1 1 0 0 0-3.99-3.99L3.84 16.17a2 2 0 0 0-.5.83l-1.32 4.35a.5.5 0 0 0 .62.62l4.35-1.32a2 2 0 0 0 .83-.5z"/><path d="m15 5 4 4"/>',
    "home": '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .71-1.53l7-6a2 2 0 0 1 2.58 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "door": '<path d="M13 4h3a2 2 0 0 1 2 2v14M2 20h3M13 20h9M10 12v.01M13 4.56v16.16a.5.5 0 0 1-.68.47L5 18.5V5.36a2 2 0 0 1 1.52-1.94l5.24-1.31A1 1 0 0 1 13 3.08Z"/>',
    "microscope": '<path d="M6 18h8M3 22h18M14 22a7 7 0 1 0 0-14h-1M9 14h2M9 12a2 2 0 0 1-2-2V6h6v4a2 2 0 0 1-2 2Z"/><path d="M12 6V3a1 1 0 0 0-1-1H9a1 1 0 0 0-1 1v3"/>',
}

WA_SVG = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.47 14.38c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.17-.17.2-.35.22-.64.07-.3-.15-1.26-.46-2.4-1.48-.88-.79-1.48-1.76-1.66-2.06-.17-.3-.02-.46.13-.6.13-.14.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.62-.92-2.22-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.8.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.88 1.21 3.07.15.2 2.1 3.2 5.08 4.49.71.3 1.27.49 1.7.63.71.23 1.36.2 1.87.12.57-.09 1.76-.72 2-1.41.25-.7.25-1.29.17-1.41-.07-.13-.27-.2-.57-.35M12.05 21.79h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.74.98 1-3.65-.24-.37a9.86 9.86 0 0 1-1.51-5.26c0-5.45 4.44-9.88 9.89-9.88a9.82 9.82 0 0 1 6.99 2.9 9.82 9.82 0 0 1 2.89 6.99c0 5.45-4.44 9.88-9.88 9.88m8.41-18.3A11.82 11.82 0 0 0 12.05 0C5.5 0 .16 5.34.16 11.89c0 2.1.55 4.14 1.59 5.94L.06 24l6.31-1.65a11.88 11.88 0 0 0 5.68 1.45h.01c6.55 0 11.89-5.34 11.89-11.89 0-3.18-1.24-6.16-3.49-8.41"/></svg>'

# Palavras que costumam violar CFM/CFO (aviso, não bloqueio).
RISKY = [r"\bgarant", r"\b100 ?%", r"\bsem dor\b", r"\bdefinitiv", r"\bo melhor\b", r"\ba melhor\b",
         r"\bmilagr", r"\bpromo[cç][aã]o\b", r"\bgr[aá]tis\b", r"\bdesconto\b", r"\bresultado garantido"]


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def walk_strings(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_strings(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj


def jsonld(b):
    data = {
        "@context": "https://schema.org",
        "@type": b.get("schema_tipo") or "LocalBusiness",
        "name": b["nome"],
        "description": b["seo"]["description"],
        "telephone": "+" + b["whatsapp"],
        "url": (b.get("dominio") or "") + "/",
        "image": (b.get("dominio") or "") + "/" + b["hero"]["imagem"],
        "areaServed": b.get("cidade"),
        "address": [
            {"@type": "PostalAddress", "streetAddress": l["endereco"], "addressLocality": l["cidade"], "addressCountry": "BR"}
            for l in b.get("locais", []) if l.get("endereco")
        ] or {"@type": "PostalAddress", "addressLocality": "Fortaleza", "addressRegion": "CE", "addressCountry": "BR"},
    }
    if b.get("instagram"):
        data["sameAs"] = [f'https://instagram.com/{b["instagram"]}']
    return json.dumps(data, ensure_ascii=False)


def logo_ctx(lg, out):
    """Define qual arquivo/filtro da logo usar em fundo claro e em fundo escuro."""
    if not lg or not lg.get("principal"):
        return None, []
    warns = []
    tom = lg.get("tom", "escuro")
    main_src, light_src = lg["principal"], lg.get("claro")
    for pth in filter(None, [main_src, light_src, lg.get("icone")]):
        if not (out / pth).exists():
            warns.append(f"logo não encontrada: {out / pth}")
    on_light = {"src": main_src, "cls": "logo--ink" if tom == "claro" else ""}
    if light_src:
        on_dark = {"src": light_src, "cls": ""}
    elif tom == "escuro":
        on_dark = {"src": main_src, "cls": "logo--invert"}
    else:
        on_dark = {"src": main_src, "cls": ""}
        if tom == "colorido":
            warns.append("logo colorida sem versão para fundo escuro (logo.claro): confira o contraste no header/rodapé")
    icon = lg.get("icone")
    return {
        "on_light": on_light, "on_dark": on_dark, "icone": icon,
        "icone_ou_logo_light": icon or main_src, "icone_ou_logo_dark": icon or (light_src or main_src),
        "mostrar_nome": lg.get("mostrar_nome", True),
    }, warns


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    brief_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    b = json.loads(brief_path.read_text(encoding="utf-8"))
    if "identidade" not in b:
        # compatibilidade com briefings antigos (tema/cores)
        b["identidade"] = {"preset": b.get("tema", "noir")}
        if b.get("cores", {}).get("accent"):
            b["identidade"]["cores"] = {"primaria": b["cores"]["accent"], "secundaria": b["cores"].get("accent_2")}
    for key in ("nome", "cidade", "whatsapp",
                "seo", "hero", "beneficios", "sobre", "tratamentos", "faq", "locais", "agendamento"):
        if key not in b:
            sys.exit(f"briefing sem o campo obrigatório: {key}")
    b["whatsapp"] = re.sub(r"\D", "", b["whatsapp"])
    for opt in ("tratamento", "titulo_profissional", "registro", "casacor", "processo", "para_quem", "depoimentos", "resultados", "rodape", "rqe", "email",
                "instagram", "dominio", "especialidade", "preloader", "genero"):
        b.setdefault(opt, None)
    if b.get("dominio"):
        b["dominio"] = b["dominio"].rstrip("/")

    prof = b.get("nome_curto") or b["nome"]
    base_msg = b.get("whatsapp_msg") or f"Olá, {prof}! Vim pelo site e gostaria de um orçamento."

    def wa_link(bairro=None):
        msg = base_msg
        if bairro and len(b["locais"]) > 1:
            msg = msg.rstrip(".!") + f" no {bairro}."
        return f'https://wa.me/{b["whatsapp"]}?text={urllib.parse.quote(msg)}'

    # ---- Identidade visual → tokens ----
    ident = idt.resolve(b["identidade"])
    tokens, warns = idt.derive(ident)
    f = ident["fontes"]
    hosted = {x["familia"] for x in ident.get("fontes_arquivos", [])}
    fams = [f.get("titulo"), f.get("texto"), f.get("destaque"), f.get("script") if (b.get("sobre", {}).get("assinatura") or ident.get("destaque") == "script") else None, f.get("mono")]
    fonts_url, fw = idt.google_fonts_url(fams, hosted)
    warns += fw
    logo, lw = logo_ctx(ident.get("logo"), out)
    warns += lw
    attrs = {
        "data-mode": ident["modo"], "data-hero": ident["hero"], "data-cards": ident["cartoes"],
        "data-em": ident["destaque"], "data-eyebrow": ident.get("eyebrow", "icone"),
        "data-logo": (ident.get("logo") or {}).get("tom", "escuro"),
    }
    style = []
    if logo and ident.get("marca_dagua"):
        # url() em variável CSS é resolvida relativa ao arquivo que a usa (css/style.css), não ao HTML
        style.append(f"--watermark: url('../{logo['icone_ou_logo_light']}')")
    if logo and (ident.get("logo") or {}).get("altura"):
        style.append(f"--logo-h: {int(ident['logo']['altura'])}px")
    html_attrs = " ".join(f'{k}="{v}"' for k, v in attrs.items()) + (f' style="{"; ".join(style)}"' if style else "")

    initials = "".join(w[0] for w in strip_accents(b["nome"]).split() if w[0].isupper())
    monogram = (initials[0] + initials[-1]) if len(initials) > 1 else (initials or "D")
    fav = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="32" fill="'
           f'{tokens["accent"]}"/>'
           f'<text x="32" y="42" font-family="Georgia,serif" font-style="italic" font-size="28" fill="{tokens["on-accent"]}" '
           f'text-anchor="middle">{monogram}</text></svg>')

    env = Environment(loader=FileSystemLoader(str(TPL)), autoescape=True, trim_blocks=True, lstrip_blocks=True)
    ctx = dict(b)
    ctx.update(
        TOKENS=tokens, FONTS_URL=fonts_url, HTML_ATTRS=html_attrs, LOGO=logo, ICONS=ICONS, WA_SVG=WA_SVG, WA_LINK=wa_link(), wa_link=wa_link,
        MONOGRAM=monogram, FAVICON=urllib.parse.quote(fav), JSONLD=jsonld(b),
        HOJE=datetime.date.today().strftime("%d/%m/%Y"),
    )

    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(env.get_template("index.html.j2").render(**ctx), encoding="utf-8")
    (out / "politica-de-privacidade.html").write_text(env.get_template("privacidade.html.j2").render(**ctx), encoding="utf-8")
    for d in ("css", "js"):
        shutil.copytree(TPL / d, out / d, dirs_exist_ok=True)
    css = idt.tokens_css(tokens)
    for fa in ident.get("fontes_arquivos", []):
        css += ("@font-face { font-family: \"%s\"; src: url(\"../%s\"); font-weight: %s; font-style: %s; font-display: swap; }\n"
                % (fa["familia"], fa["arquivo"], fa.get("peso", 400), fa.get("estilo", "normal")))
        if not (out / fa["arquivo"]).exists():
            warns.append(f'fonte própria não encontrada: {out / fa["arquivo"]}')
    (out / "css" / "tokens.css").write_text(css, encoding="utf-8")
    (out / "identidade.resolvida.json").write_text(json.dumps({"identidade": ident, "tokens": tokens}, ensure_ascii=False, indent=2), encoding="utf-8")
    dom = b.get("dominio") or ""
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n" + (f"Sitemap: {dom}/sitemap.xml\n" if dom else ""), encoding="utf-8")
    if dom:
        (out / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"  <url><loc>{dom}/</loc><lastmod>{datetime.date.today()}</lastmod></url>\n</urlset>\n", encoding="utf-8")

    # ---- Avisos ----
    if fonts_url and idt.check_url(fonts_url) is False:
        warns.append("Google Fonts recusou a URL (algum peso/itálico inexistente?): " + fonts_url)
    for path, s in walk_strings(b):
        if path.startswith("_"):
            continue
        if "TODO" in s:
            warns.append(f"TODO pendente em {path}: {s}")
        if path.endswith(("imagem", "imagem_mobile", "imagem_fundo", "src")) and s and not (out / s).exists():
            warns.append(f"imagem não encontrada: {out / s}  ({path})")
        low = s.lower()
        for pat in RISKY:
            if re.search(pat, low):
                warns.append(f"revisar promessa publicitária (CDC) em {path}: \"{s[:80]}\"")
                break
    if len(b["seo"]["description"]) > 160:
        warns.append(f'seo.description tem {len(b["seo"]["description"])} caracteres (ideal ≤ 160)')
    if b.get("depoimentos") and not b["depoimentos"].get("itens") and not b["depoimentos"].get("link_avaliacoes"):
        warns.append("depoimentos sem itens nem link — remova o bloco para esconder a seção")

    print(f"✓ Site gerado em {out.resolve()}")
    print(f"  identidade: modo {ident['modo']} · hero {ident['hero']} · cartões {ident['cartoes']} · destaque {ident['destaque']}"
          f" · fontes {f.get('titulo')} / {f.get('texto')} / {f.get('destaque')}")
    print(idt.report(tokens))
    for w in warns:
        print("  ! " + w)


if __name__ == "__main__":
    main()
