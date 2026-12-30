"""Makes the light theme from the dark CSS. tools/site.py runs it on every build, so it can't go stale.
Every colour in the main <style> block is rewritten for a light page and scoped to html.light. Rules already
written for html.light by hand are kept as they are and win, then light-extra.css has the last word."""
import re, os, colorsys

def clamp(x): return max(0, min(1, x))

def mapc(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
    if s < 0.18 or l > 0.97 or l < 0.03:          # neutrals
        if l < 0.02:   nl, h2, s2 = 0.968, 40/360, 0.10     # page -> warm off-white
        elif l < 0.13: nl, h2, s2 = 1.0 - (l-0.02)*0.18, 40/360, 0.08   # surfaces -> white
        elif l < 0.30: nl, h2, s2 = 0.905 - (l-0.13)*0.55, 30/360, 0.05 # borders -> soft greys
        else:
            nl = 1 - l; h2 = h; s2 = min(s, 0.06)
            if nl < 0.08: nl = 0.08                           # text -> near-black, not pure
        r2, g2, b2 = colorsys.hls_to_rgb(h2, nl, s2)
    elif l >= 0.5:                                # bright accent used on dark -> deeper version
        nl = clamp(0.30 + (l-0.5)*0.35)
        r2, g2, b2 = colorsys.hls_to_rgb(h, nl, clamp(s*0.9))
    else:                                         # dark tinted surfaces -> light tints
        nl = clamp(1 - l*0.9)
        r2, g2, b2 = colorsys.hls_to_rgb(h, max(nl, 0.88), clamp(s*0.7))
    return round(r2*255), round(g2*255), round(b2*255)

def hexfix(m):
    hx = m.group(1)
    if len(hx) in (3, 4): hx = ''.join(c*2 for c in hx[:3])
    elif len(hx) == 8: hx = hx[:6]
    r, g, b = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
    return '#%02x%02x%02x' % mapc(r, g, b)

def rgbafix(m):
    parts = [p.strip() for p in m.group(2).split(',')]
    r, g, b = (int(float(x)) for x in parts[:3])
    a = parts[3] if len(parts) > 3 else None
    if (r, g, b) == (0, 0, 0) and a is not None:           # shadows / scrims stay dark
        try: af = float(a)
        except ValueError: af = 1
        return 'rgba(0,0,0,%s)' % (round(af*0.45, 3) if af < 0.5 else a)
    r2, g2, b2 = mapc(r, g, b)
    return ('rgba(%d,%d,%d,%s)' % (r2, g2, b2, a)) if a is not None else ('rgb(%d,%d,%d)' % (r2, g2, b2))

COL = re.compile(r'#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b')
RGB = re.compile(r'(rgba?)\(([^)]*)\)')
def cut(s, sep):
    """Split on sep, but not inside brackets or quotes (:is(a,b), url("data:a;b"))."""
    out, buf, depth, q = [], '', 0, ''
    for ch in s:
        if q: q = '' if ch == q else q
        elif ch in '"\'': q = ch
        elif ch in '([': depth += 1
        elif ch in ')]': depth -= 1
        elif ch == sep and not depth: out.append(buf); buf = ''; continue
        buf += ch
    return out + [buf]
def fixdecls(d):
    out = []
    for decl in cut(d, ';'):
        if ':' not in decl: continue
        prop, val = decl.split(':', 1)
        if not (COL.search(val) or RGB.search(val) or 'white' in val or 'black' in val): continue
        if prop.strip().startswith('--') and not (COL.search(val) or RGB.search(val)): continue
        v = RGB.sub(rgbafix, COL.sub(hexfix, val))
        v = re.sub(r'\bwhite\b', '#1a1a1a', v) if prop.strip() in ('color', 'fill', 'stroke') else v
        out.append(prop.strip() + ':' + v.strip())
    return ';'.join(out)

SKIP = re.compile(r'chhero|chph\.big|chactor|chplay|chbio|chlbl|ssign|book|\.b2|bname|bmeta|bkick|\.vol\b|\.cal\b|\.cal[mdw]\b|\.cal\.sm|fccal|firstcall|\.fc[a-z]+|op-art|poster|\.ticket|readnote|notebar|\.rn[a-z]+|slackpill|navslack')
def scope(sel):
    res = []
    for s in cut(sel, ','):
        s = s.strip()
        if not s or SKIP.search(s) or 'html.light' in s: continue
        if s.startswith(':root'): res.append('html.light' + s[5:])
        elif s.startswith('html'): res.append('html.light' + s[4:])
        else: res.append(':where(html.light) ' + s)
    return ','.join(res)

def walk(css):
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find('{', i)
        if j < 0: break
        head = css[i:j].strip()
        # find matching brace
        depth, k = 1, j+1
        while depth and k < n:
            if css[k] == '{': depth += 1
            elif css[k] == '}': depth -= 1
            k += 1
        body = css[j+1:k-1]
        i = k
        head = re.sub(r'/\*.*?\*/', '', head, flags=re.S).strip()
        if head.startswith('@media') or head.startswith('@supports'):
            inner = walk(body)
            if inner: out.append(head + '{' + inner + '}')
        elif head.startswith('@'):
            continue
        else:
            d = fixdecls(re.sub(r'/\*.*?\*/', '', body, flags=re.S))
            sc = scope(head)
            if d and sc: out.append(sc + '{' + d + '}')
    return '\n'.join(out)

def byhand(css):
    """The html.light rules people wrote themselves, untouched."""
    out, i = [], 0
    while (j := css.find('{', i)) >= 0:
        head = re.sub(r'/\*.*?\*/', '', css[i:j], flags=re.S).strip(); depth, k = 1, j+1
        while depth and k < len(css): depth += (css[k] == '{') - (css[k] == '}'); k += 1
        body = css[j+1:k-1]; i = k
        if head.startswith(('@media', '@supports')):
            inner = byhand(body)
            if inner: out.append(head + '{' + inner + '}')
        elif not head.startswith('@'):
            sel = [x.strip() for x in cut(head, ',') if 'html.light' in x]
            if sel: out.append(','.join(sel) + '{' + body + '}')
    return '\n'.join(out)

def add(page):
    css = re.search(r'<style>(.*?)</style>', page, re.S).group(1)
    light = walk(css); assert light.count('{') > 300, 'light theme came out too small'
    extra = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'light-extra.css'), encoding='utf8').read()
    return page.replace('</style>', '</style>\n<style id="light-theme">\n' + light + '\n' + byhand(css) + '\n' + extra + '\n</style>', 1)
