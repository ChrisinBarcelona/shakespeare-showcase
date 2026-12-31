#!/usr/bin/env python3
"""Builds shakespeareshow.actor. The working files are encrypted, because this repo is public.

  python3 tools/site.py open    unlock vault/cast.enc into private/ (git ignores that folder)
  python3 tools/site.py build   turn private/ back into index.html and vault/*.enc

Edit private/app.html (company site: cast, scenes, scripts), private/mise.html (Mise en scène logic,
the cast login only) or private/public.html (audience page).
Both logins come from the environment and are never written here:
  SS_CAST="username:password"  SS_THEATRE="username:password"
Needs: pip install cryptography playwright
"""
import os,sys,re,io,gzip,json,base64,tarfile,random,html,urllib.parse
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
def login(v):
    u,p=os.environ[v].split(":",1); u=u.strip().lower(); p=p.strip(); return (u+":"+p[:1].lower()+p[1:]).encode()
def key(secret,salt): return PBKDF2HMAC(hashes.SHA256(),32,salt,600000).derive(secret)
def seal(path,data,secret):
    # the salt changes only with the password, so people stay logged in between updates
    salt=os.urandom(16)
    if os.path.exists(path):
        old=open(path,"rb").read()
        try: AESGCM(key(secret,old[:16])).decrypt(old[16:28],old[28:],None); salt=old[:16]
        except Exception: pass
    iv=os.urandom(12); open(path,"wb").write(salt+iv+AESGCM(key(secret,salt)).encrypt(iv,gzip.compress(data,9),None))
def unseal(path,secret):
    d=open(path,"rb").read(); return gzip.decompress(AESGCM(key(secret,d[:16])).decrypt(d[16:28],d[28:],None))
def do_open():
    tarfile.open(fileobj=io.BytesIO(unseal("vault/source.enc",login("SS_CAST")))).extractall(".",filter="data"); print("Unlocked into private/")

PLAYS=[("Macbeth","macbeth","#D8432A","Three witches, one prophecy, a crown soaked in blood."),
 ("A Midsummer Night's Dream","midsummer","#86B566","Four lovers, one forest, and the fairies who toy with them."),
 ("Hamlet","hamlet","#7FA2BE","A prince, a ghost, and a murder to avenge."),
 ("The Taming of the Shrew","shrew","#E5A92A","Kate and Petruchio: a duel of wits at full speed."),
 ("Richard III","richard","#9461BE","He killed her husband. Now he wants her in his bed."),
 ("As You Like It","ayli","#B9B45A","Exiles and lovers, lost in the Forest of Arden."),
 ("Coriolanus","coriolanus","#D9822B","A war hero who can’t stand the people he saved.")]
NUM="zero one two three four five six seven eight nine ten".split()
def artwork():
    """Same emblems and figures as the posters (posters/source/gen.py)."""
    src=open("posters/source/gen.py").read(); g={}
    exec("import math,random\nINK='#111010'\n"+src[src.index("def person("):src.index("THEMES = {")]+src[src.index("def grass("):src.index("def esc(")],g)
    g["boar"]=re.search(r' d="([^"]+)"',open("posters/source/boar.svg").read()).group(1); return g
def shrink(s): return re.sub(r"\d+\.\d{2,}",lambda m:f"{float(m.group()):.1f}",s)
def slug(n):
    import unicodedata
    return re.sub(r"[^a-z0-9]+","-","".join(c for c in unicodedata.normalize("NFD",n.lower()) if not unicodedata.combining(c))).strip("-")
def footsign(t):
    """Sets the show's name in the audience page footer as a title, with the credit under it."""
    name="<span>The Passion of Shakespeare</span>"; a,b=t.rsplit("<footer>",1); assert b.count(name)==1 and a.count("</style>")==1
    css="""footer .sign{order:-1;font-size:15px;line-height:1.3;margin-right:12px}footer .sign b{display:block;font:600 37px/.95 "Inter Tight",Inter,sans-serif;letter-spacing:-.04em;color:var(--white);margin-bottom:10px}footer .sign b span{display:block;color:var(--grey)}@media(max-width:899px){footer .sign{flex:0 0 100%;margin:0 0 18px}}\n"""
    return a.replace("</style>",css+"</style>")+"<footer>"+b.replace(name,'<p class="sign"><b>The Passion <span>of Shakespeare</span></b>A Chris Kelly Production</p>')
def public(d):
    g=artwork(); rnd=random.Random("company"); e=html.escape; motif,person=g["motif"],g["person"]
    garland=f'<svg class="garland" viewBox="440 0 200 700" preserveAspectRatio="xMidYMin meet" aria-hidden="true">{motif("all",540,0,700,"#D8432A",rnd)}</svg>'
    folk=f'<svg class="folk" viewBox="200 0 680 146" preserveAspectRatio="xMidYMax meet" aria-hidden="true">{g["FIGS"]["all"](146,130)}</svg>'
    grass="data:image/svg+xml,"+urllib.parse.quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 26" preserveAspectRatio="none"><path fill="#111010" d="{shrink(g["grass"](26,rnd,1080))}"/></svg>',safe=" =:/'")
    have={c["play"] for c in d["chars"]}; plays=[p for p in PLAYS if p[0] in have]; col={p[0]:p[2] for p in PLAYS}; cards=""
    for name,k,c,hook in plays:
        r=random.Random(k); gy=894
        if k=="richard": m=f'<rect x="537" y="-3000" width="6" height="3110"/><circle cx="540" cy="350" r="245" fill="#B492D2"/><path transform="translate(346,135)" fill-rule="evenodd" d="{g["boar"]}"/>'
        elif k=="ayli": m=motif(k,540,130,900,c,r)
        else: m=motif(k,540,60,730,c,r)+('' if k in("hamlet","midsummer","coriolanus") else '<rect x="537" y="-3000" width="6" height="3000"/>')
        cards+=f'<article class="play" style="--c:{c}"><div class="panel"><svg viewBox="230 0 620 900" aria-hidden="true">{m}{g["FIGS"][k](gy,130)}</svg><div class="grass"></div></div><div class="cap"><b>{e(name)}</b><p>{e(hook)}</p></div></article>'
    cast=""
    for n in sorted(d["cast"],key=lambda n:(-d["words"].get(n,0),n)):
        ps=[p for p in d["parts"] if p["actor"]==n]
        if not ps: continue
        c=col.get(ps[0]["play"],"#D8432A"); src=d["heads"].get(n)
        pic=f'<img src="/{src}" alt="{e(n)}" loading="lazy">' if src else f'<svg viewBox="-60 0 120 130" aria-hidden="true">{person(0,132,125,"woman" if n in d["women"] else "man")}</svg>'
        bio="".join(f"<p>{e(x)}</p>" for x in d["bio"].get(n,[])); link=d["profile"].get(n)
        if link: bio+=f'<p><a href="{e(link)}" target="_blank" rel="noopener">{"IMDb" if "imdb." in link else "Instagram" if "instagram." in link else "Website"}</a></p>'
        cast+=f'<li><div class="pic" style="--c:{c}">{pic}</div><h3>{e(n)}</h3><p class="as">{e(" · ".join(p["name"] for p in ps))}</p>'+(f'<details><summary>About {e(n.split()[0])}</summary>{bio}</details>' if bio else "")+"</li>"
    import datetime
    dates="".join((lambda x,i:f'<li><span>{x:%A}</span><b>{x.day}</b><span>{x:%B}</span><small>{"Opening night" if i==0 else "20:00"}</small></li>')(datetime.date.fromisoformat(s),i) for i,s in enumerate(d["shows"]))
    crew=". ".join(f'<b>{e(c["name"])}</b>, {e(c["role"].lower())}' for c in d["crew"] if c["name"]!="Chris Kelly"); crew=f'<p class="crew">{crew}.</p>' if crew else ""
    t=open("private/public.html",encoding="utf8").read(); n=NUM[len(plays)]
    for k,v in dict(GARLAND=shrink(garland),FOLK=shrink(folk),GRASS=grass,PLAYS=shrink(cards),CAST=cast,DATES=dates,CREW=crew,NPLAYS=n,NPLAYSCAP=n.capitalize(),ONLINE=d["tickets"]["online"],DOOR=d["tickets"]["door"],SEATS=str(d["house"]["seats"])).items(): t=t.replace("{{"+k+"}}",v)
    assert "{{" not in t; open("index.html","w",encoding="utf8").write(footsign(t))

GET="""()=>({cast:CAST,parts:PARTS.map(p=>({name:p.name,actor:p.actor,play:playOf(p)})),chars:CHARS.map(c=>({play:c.play})),words:Object.fromEntries(CAST.map(n=>[n,PARTS.filter(p=>p.actor===n).reduce((a,p)=>a+p.words,0)])),
 bio:BIO,profile:PROFILE,heads:HEADSHOT,shows:SHOWS_CONF,tickets:TICKETS,house:HOUSE,crew:CREW,women:["Chrystele Alix","Sarah Burns","Ella Arkeus","Jessica Kollande","Anna Maud","Rebecca Tanwen","Alina Anghel","Jacqueline Moré"]})"""
def theatre(page,app):
    """What a theatre sees: a still copy of the six pitch pages. No scripts, notes or rehearsals are inside it."""
    pages=page.evaluate("""()=>{const out=[];for(const L of ["en","ca"]){LANG=L;for(const [k,l] of VENUE_PAGES){history.replaceState(null,"","#"+k);route();const v=document.getElementById("view").cloneNode(true);
      v.querySelectorAll(".ctools,.shctl,.copycap,[data-copycap],[data-dl-img],script,.cempty,[data-apply]").forEach(e=>e.remove());v.querySelectorAll("a.vnolink").forEach(e=>e.replaceWith(...e.childNodes));
      out.push([L,k,L==="ca"?VENUE_PAGES_CA[k]:l,v.innerHTML])}}return out}""")
    css="".join(re.findall(r"<style>.*?</style>",app,re.S)); fonts="".join(re.findall(r'<link[^>]+fonts\.g[^>]+>',app))
    js="""(function(){var L="en",v=document.getElementById("view");try{L=localStorage.getItem("ss_lang")==="ca"?"ca":"en"}catch(e){}
function go(){var h=(location.hash||"#pitch").slice(1);if(!document.getElementById("t-en-"+h))h="pitch";document.documentElement.lang=L;v.innerHTML=document.getElementById("t-"+L+"-"+h).innerHTML;
 document.getElementById("nav").innerHTML=P.filter(function(p){return p[0]===L}).map(function(p){return '<a href="#'+p[1]+'"'+(p[1]===h?' class="on" aria-current="page"':"")+">"+p[2]+"</a>"}).join("");document.body.classList.remove("menuopen");scrollTo(0,0)}
addEventListener("hashchange",go);document.addEventListener("click",function(e){var t=e.target.closest("[data-setlang],[data-shelf],#menubtn,img[data-full],#out");if(!t)return;
 if(t.dataset.setlang){L=t.dataset.setlang;try{localStorage.setItem("ss_lang",L)}catch(x){}go()}else if(t.id==="menubtn")document.body.classList.toggle("menuopen");else if(t.id==="out"){try{localStorage.removeItem("ss_key")}catch(x){}location.replace("/")}
 else if(t.dataset.shelf){var s=t.closest(".shelfwrap").querySelector(".shelf");s.scrollBy({left:t.dataset.shelf*Math.max(320,s.clientWidth*.7),behavior:"smooth"})}else open(t.dataset.full)});go()})()"""
    head=re.search(r'<body.*?<main',app,re.S).group(0)
    head=re.sub(r'<button class="themebtn".*?</button>','',head,flags=re.S); foot='<footer class="sitefoot"><span>Contact: Chris Kelly</span><a href="mailto:chris@chriskelly.it">Email me</a><a href="https://wa.me/34603766507">WhatsApp +34 603 766 507</a><button class="btn sm" id="out">Log out</button><span class="legal">Produced through Arms and Legs S.L.</span></footer>'
    return ('<!DOCTYPE html><html lang="en" data-theme="halcyon"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>The Passion of Shakespeare: for theatres</title>'
      +fonts+css+"</head>"+head+' class="wrap" id="view" tabindex="-1"></main>'+foot+"".join(f'<template id="t-{l}-{k}">{h}</template>' for l,k,_,h in pages)
      +"<script>var P="+json.dumps([[l,k,n] for l,k,n,_ in pages],ensure_ascii=False)+";"+js+"</script></body></html>")
def mise(app):
    """Puts private/mise.html inside the cast's copy, after the light theme is made so its own colours stay as drawn."""
    assert app.count("<!--MISE-->")==1
    return app.replace("<!--MISE-->",'<script type="text/plain" id="misesrc">'+base64.b64encode(open("private/mise.html","rb").read()).decode()+"</script>")
def build():
    from playwright.sync_api import sync_playwright
    cast,th=login("SS_CAST"),login("SS_THEATRE"); app=open("private/app.html",encoding="utf8").read(); os.makedirs("vault",exist_ok=True)
    with sync_playwright() as p:
        b=p.chromium.launch(); page=b.new_page(); page.route("**/*",lambda r:r.fulfill(body=app if r.request.resource_type=="document" else "",content_type="text/html") if r.request.url.startswith("https://build.local/") and r.request.resource_type=="document" else r.abort())
        page.goto("https://build.local/"); public(page.evaluate(GET))
        page.add_init_script("window.SS_THEATRE=1"); page.goto("https://build.local/#x"); page.reload(); t=theatre(page,app); b.close()
    import mklight; seal("vault/cast.enc",mise(mklight.add(app)).encode(),cast); seal("vault/theatre.enc",t.encode(),th)
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode="w") as f: f.add("private")
    seal("vault/source.enc",buf.getvalue(),cast); print("Built index.html and vault/")
{"open":do_open,"build":build}[sys.argv[1]]()
