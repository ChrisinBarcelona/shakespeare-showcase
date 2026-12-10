# Instagram set for The Passion of Shakespeare at The BCN Studio (Dec 2026).
# Same artwork as the website posters (gen.py); copy for the BCN Studio run.
# Writes art-only HTML pages (for shoot.js) plus specs.json describing every text layer,
# so the text can be laid on top as editable type (e.g. in Figma).
# Usage: python3 social.py <fonts dir> <out dir>
import os, sys, json, random
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen.py")).read().split("os.makedirs(")[0]
exec(SRC)

KICK = "COMING IN 2027 · THE BCN STUDIO"
FOOT_L = "Opens 24 April  ·  The BCN Studio"
FOOT_R = "Sat & Sun  ·  20:00"
SHOW = "The Passion of Shakespeare"
INFO = ["Weekends from Saturday 24 April 2027  ·  20:00",
        "The BCN Studio  ·  C/ d’Elkano 26, Poble-sec, Barcelona",
        "€15 online  ·  €17 at the door  ·  shakespeareshow.actor"]
PIECES = [  # key, art (gen.py motif/figures), bg, h1, h2, hook (None = key information)
    ("passion", "all", "#D8432A", "The Passion", "of Shakespeare", None),
    ("richard", "richard", "#9461BE", "Richard III", SHOW, "He killed her husband. Now he wants her in his bed."),
    ("midsummer", "midsummer", "#86B566", "A Midsummer Night's Dream", SHOW, "Four lovers, one forest, and the fairies who toy with them."),
    ("coriolanus", "coriolanus", "#D9822B", "Coriolanus", SHOW, "A war hero who can’t stand the people he saved."),
    ("shrew", "shrew", "#E5A92A", "The Taming of the Shrew", SHOW, "Kate and Petruchio: a duel of wits at full speed."),
    ("ayli", "ayli", "#B9B45A", "As You Like It", SHOW, "Exiles and lovers, lost in the Forest of Arden."),
    ("hamlet", "hamlet", "#7FA2BE", "Hamlet", SHOW, "A prince, a ghost, and a murder to avenge."),
    ("macbeth", "macbeth", "#D8432A", "Macbeth", SHOW, "Three witches, one prophecy, a crown soaked in blood."),
]

def wrap600(text, size, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if measure(t, "Inter600", size) > width and cur: lines.append(cur); cur = w
        else: cur = t
    return lines + [cur]

import re as _re
_BOAR = _re.search(r' d="([^"]+)"', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "boar.svg")).read()).group(1)
def boar_moon(tall):
    # Richard III: the boar from the Figma poster, hanging in a full moon (replaces the crown)
    cx, cy, r, bh, top = (540, 470, 360, 640, 170) if tall else (540, 300, 250, 430, 95)
    k = bh / 430.0; bw = 388 * k
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#B492D2"/>'
            f'<path transform="translate({cx-bw/2:.1f},{top}) scale({k:.4f})" fill="{INK}" fill-rule="evenodd" d="{_BOAR}"/>')

def art(key, bg, W, H, pid, close=True):
    rnd = random.Random(pid + str(H))
    tall = H > 1500
    ground = H * (.52 if not tall else .56)
    figh = 130 if not tall else 170
    return "".join([f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs><filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.2 1.05"/></filter>',
        f'<radialGradient id="vig" cx=".5" cy=".38" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".28"/></radialGradient></defs>',
        f'<rect width="{W}" height="{H}" fill="{bg}"/>',
        (lambda m: boar_moon(tall) if key == "richard" else f'<g fill="{INK}">{m}</g>')(motif(key, W/2, 0 if key not in ("hamlet","midsummer","ayli") else H*.05, ground - figh - 20 if key != "ayli" else ground+8, bg, rnd)),
        f'<g fill="{INK}">{FIGS[key](ground + 6, figh)}</g>',
        f'<path d="{grass(ground, rnd, W)}" fill="{INK}"/><rect y="{ground+40}" width="{W}" height="{H-ground}" fill="{INK}"/>',
        f'<rect width="{W}" height="{H}" fill="url(#vig)"/>'] + ([f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity=".12"/></svg>'] if close else []))

def full(p, W, H):
    """The finished piece: website art plus the copy, in the site's fonts."""
    pid, key, bg, h1, h2, hook = p
    tall = H > 1500
    texts, _ = layout(p, W, H)
    out = [art(key, bg, W, H, "company" if pid == "passion" else pid, close=False)]
    hooks = [t for t in texts if t["name"].startswith("Hook")]
    if hooks:  # rewrap the hook into balanced lines
        full_hook = " ".join(t["text"] for t in hooks); size = hooks[0]["size"]; y0 = hooks[0]["top"] + .969 * size
        tw = measure(full_hook, "Inter600", size); cap = 780 if tall else W - 160
        lines = wrap600(full_hook, size, cap if tw <= cap else min(cap, tw / 2 * 1.12))
        texts = [t for t in texts if not t["name"].startswith("Hook")] + [dict(hooks[0], name=f"Hook {i}", text=l, top=y0 + i * size * 1.3 - .969 * size) for i, l in enumerate(lines)]
    for t in texts:
        base = t["top"] + .969 * t["size"]
        if t["name"] in ("Title", "Subtitle"):
            out.append(f'<text x="{t["x"]:.0f}" y="{base:.0f}" font-family="Tight" font-weight="600" font-size="{t["size"]:.0f}" letter-spacing="{-t["size"]*.045:.1f}" fill="{t["color"]}">{esc(t["text"])}</text>')
        else:
            w = 600 if t["style"] == "Semi Bold" else 500
            anchor = ' text-anchor="end"' if t.get("align") == "RIGHT" else ""
            ls = f' letter-spacing="{t["ls"]:.2f}"' if t["ls"] else ""
            out.append(f'<text x="{t["x"]:.0f}" y="{base:.0f}"{anchor} font-family="Inter" font-weight="{w}" font-size="{t["size"]:.0f}"{ls} fill="{t["color"]}" fill-opacity="{t["opacity"]}">{esc(t["text"])}</text>')
    out.append(f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity=".12"/></svg>')
    return "".join(out)

def T(name, text, style, size, x, base, color, op=1, ls=0, align="LEFT"):
    return dict(name=name, text=text, style=style, size=round(size, 1), x=round(x, 1), top=round(base - .969 * size, 1),
                color=color, opacity=op, ls=round(ls, 2), align=align)

def tight_ls(text, s):
    # Inter Tight look with plain Inter: letter-spacing that gives the same width
    return (measure(text, "Tight", s, -s * .045) - measure(text, "Inter600", s)) / max(1, len(text))

def layout(p, W, H):
    pid, key, bg, h1, h2, hook = p
    tall = H > 1500
    ground = H * (.52 if not tall else .56)
    M = 80; TW = W - 2 * M
    fs = 28 if not tall else 32
    by = H - (60 if not tall else 100)
    foot = [T("Footer left", FOOT_L, "Semi Bold", fs, M, by, WHITE),
            T("Footer right", FOOT_R, "Medium", fs - 4, W - M, by, GREY, align="RIGHT")]
    if tall: foot.append(T("Footer link", "shakespeareshow.actor", "Medium", fs - 4, M, by + 46, GREY))
    limit = by - fs - 46
    two = h2 == "of Shakespeare"
    for k in [1, .94, .88, .82, .76, .7, .64]:
        out = []
        y = ground + (84 if not tall else 120)
        ks = 24 if not tall else 28
        out.append(T("Kicker", KICK, "Semi Bold", ks, M, y, GREY, ls=ks * .02))
        cap = (128 if not tall else 150) * k
        if two: s1 = s2 = min(fit(h1, cap, TW), fit(h2, cap, TW))
        else: s1 = fit(h1, cap, TW); s2 = fit(h2, (60 if not tall else 70) * k, TW)
        y += s1 * .92 + 10
        out.append(T("Title", h1, "Semi Bold", s1, M - s1 * .04, y, WHITE, ls=tight_ls(h1, s1)))
        y += s2 * (.98 if two else 1.12)
        out.append(T("Subtitle", h2, "Semi Bold", s2, M - s2 * .04, y, GREY, ls=tight_ls(h2, s2)))
        qs = round((32 if not tall else 38) * max(k, .8))
        y += qs * 2.1
        if hook:
            for i, line in enumerate(wrap600(hook, qs, TW)):
                out.append(T(f"Hook {i+1}", line, "Semi Bold", qs, M, y, WHITE, op=.9)); y += qs * 1.3
        else:
            for i, line in enumerate(INFO):
                s = qs if i == 0 else round(qs * .8)
                out.append(T(f"Info {i+1}", line, "Semi Bold" if i == 0 else "Medium", s, M, y, WHITE if i == 0 else WHITE, op=1 if i == 0 else .8))
                y += s * 1.45
        if y - qs < limit: break
    return out + foot, (ground, k)

if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "html"), exist_ok=True)
    jobs, specs = [], {}
    for p in PIECES:
        for (W, H, t) in [(1080, 1350, "post"), (1080, 1920, "story")]:
            name = f"{p[0]}-{t}"
            open(os.path.join(OUT, "html", name + ".html"), "w").write(
                f"<!doctype html><html><head><meta charset='utf-8'><style>html,body{{margin:0;background:#000}}</style></head><body>{art(p[1], p[2], W, H, "company" if p[0]=="passion" else p[0])}</body></html>")
            jobs.append([name, W, H])
            open(os.path.join(OUT, "html", "full-" + name + ".html"), "w").write(
                f"<!doctype html><html><head><meta charset='utf-8'><style>{FONTS}html,body{{margin:0;background:#000}}</style></head><body>{full(p, W, H)}</body></html>")
            jobs.append(["full-" + name, W, H])
            texts, (g, k) = layout(p, W, H)
            specs[name] = dict(W=W, H=H, bg=p[2], ground=g, scale=k, texts=texts)
    json.dump(jobs, open(os.path.join(OUT, "jobs.json"), "w"))
    json.dump(specs, open(os.path.join(OUT, "specs.json"), "w"), ensure_ascii=False, indent=1)
    print(len(jobs), {n: s["scale"] for n, s in specs.items()})
