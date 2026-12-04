#!/usr/bin/env python3
"""Portable reconstruction of the archived 5.2 rendered application.

Original graph, search index and 4.3.3 legacy HTML are copied without alteration.
Entity routes are regenerated independently; this is not the unrecovered original build.cjs.
"""
import argparse, collections, html, json, pathlib, re, shutil, subprocess, sys
from urllib.parse import urlparse
ROOT=pathlib.Path(__file__).resolve().parent
REPO=ROOT.parent.parent
R=ROOT/"rendered"
def require(ok, msg):
    if not ok: raise ValueError(msg)
def esc(x):
    if not isinstance(x,str): x=json.dumps(x,ensure_ascii=False,separators=(",",":"))
    return html.escape(x, quote=True)
def link(value):
    s=str(value)
    if urlparse(s).scheme in ("http","https") and urlparse(s).netloc:
        return f'<a href="{esc(s)}" rel="noopener noreferrer" target="_blank">{esc(s)}</a>'
    return esc(value)
def read(path): return path.read_bytes().decode("utf-8")
def write(path,text): path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(text.encode("utf-8"))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=pathlib.Path,default=REPO/"dist-v52")
    p.add_argument("--base-url",default="https://mesquita1991.github.io/japan-enciclopedia-musicologica/")
    args=p.parse_args(); out=args.out.resolve(); url=args.base_url.rstrip("/")+"/"; prefix=urlparse(url).path
    require(urlparse(url).scheme in ("https","http") and prefix.startswith("/") and prefix.endswith("/"),"invalid base")
    require(not out.exists() or not any(out.iterdir()),"output must be empty")
    out.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(ROOT/"restore.py"),str(out/"graph.json")],check=True)
    g=json.loads(read(out/"graph.json")); nodes={x["id"]:x for x in g["entities"]}
    im=json.loads(read(R/"index-manifest.json"))
    index_raw="".join(read(REPO/x["file"]) for x in im["segments"])
    require(len(index_raw.encode("utf-16-le"))//2==im["chars"],"index length")
    ix=json.loads(index_raw); index={x["id"]:x for x in ix}; paths={x["id"]:x["path"] for x in ix}
    require(len(ix)==len(index)==len(nodes)==4212 and set(index)==set(nodes),"index coverage")
    require(len(set(paths.values()))==4212 and all(re.fullmatch(r"/e/[a-f0-9]{16}\.html",x) for x in paths.values()),"routes")
    require(all(index[id]["type"]==n["type"] and index[id]["label"]==n["label"] and index[id]["status"]==n["status"] for id,n in nodes.items()),"index metadata")
    claims={x["id"]:x for x in g["assertions"]}; require(len(claims)==7356,"claim IDs")
    require(all(c["subject"] in nodes and all(s in nodes for s in c.get("sourceIds",[])) for c in claims.values()),"claim subjects/sources")
    require(all(all(s in nodes for s in r.get("sources",[])) for r in g["relations"]),"relation sources")
    require(all(all(c in claims for c in f.get("claimIds",[])) for f in g["conflicts"]),"conflict claim references")
    write(out/"index.json",index_raw)
    shutil.copyfile(R/"audit.json",out/"audit.json")
    shutil.copyfile(R/"style.css",out/"style.css")
    shutil.copyfile(REPO/"index.html",out/"legacy.html")
    def clean(s):
        return re.sub(r'<script\b[^>]*src="https://vercel\.live/[^"]+"[^>]*></script>','',s)
    def adapt(s):
        s=clean(s).replace("https://japan-enciclopedia-musicologica.vercel.app/",url)
        return re.sub(r'\b(href|src|action)="/(?!/)',lambda m:m.group(1)+'="'+prefix,s)
    source=read(R/"index.html"); home=adapt(source)
    write(out/"index.html",home)
    js=read(R/"app.js")
    require("a.href=n.path;" in js and "fetch('/index.json')" in js,"original JS markers")
    js=js.replace("a.href=n.path;","a.href="+json.dumps(prefix)+"+n.path.slice(1);")
    js=js.replace("fetch('/index.json')","fetch("+json.dumps(prefix+"index.json")+")")
    js=js.replace("n.status,n.path])","n.status,"+json.dumps(url)+"+n.path.slice(1)])")
    write(out/"app.js",js)
    for name in ("robots.txt","sitemap.xml"):
        write(out/name,read(R/name).replace("https://japan-enciclopedia-musicologica.vercel.app/",url))
    write(out/".nojekyll","")
    import xml.etree.ElementTree as ET
    original_sitemap=ET.fromstring(read(R/"sitemap.xml"))
    indexable={urlparse(x.text).path for x in original_sitemap.findall(".//{*}loc")}
    require(len(indexable)==255 and "/" in indexable and indexable-{"/"} <= set(paths.values()),"sitemap coverage")
    labels={k:html.unescape(v) for k,v in re.findall(r'<option value="([^"]+)">([^<]+?) \(\d+\)</option>',source)}
    header=re.search(r"<body>([\s\S]*?)<main\b",home).group(1)
    footer=re.search(r"(<footer>[\s\S]*?</footer>)",home).group(1)
    rel=collections.defaultdict(list); byclaim=collections.defaultdict(list); byconf=collections.defaultdict(list)
    for r in g["relations"]:
        rel[r["from"]].append(("→",r["to"],r))
        if r["to"]!=r["from"]: rel[r["to"]].append(("←",r["from"],r))
    for c in claims.values(): byclaim[c["subject"]].append(c)
    for f in g["conflicts"]:
        for id in {claims[c]["subject"] for c in f.get("claimIds",[])}: byconf[id].append(f)
    def node_link(id):
        return f'<a href="{esc(prefix+paths[id][1:])}">{esc(nodes[id]["label"])}</a>'
    def sources(ids):
        if not ids: return ""
        return '<details><summary>Fontes ('+str(len(ids))+')</summary>'+''.join('<p>'+node_link(s)+'</p>' for s in ids)+'</details>'
    for id,n in nodes.items():
        typ=labels.get(n["type"],n["type"]); label=n["label"]; path=paths[id]
        body=[f'<div class="kicker">{esc(typ)}</div><h1>{esc(label)}</h1><p class="status">{esc(n["status"])}</p>',
              f'<p><a href="{esc(prefix+"?types="+n["type"])}">Todas as entidades deste tipo</a></p><dl><dt>ID</dt><dd>{esc(id)}</dd>']
        for k,values in n["attributes"].items():
            body.append('<dt>'+esc(k)+'</dt>'+''.join('<dd>'+link(v)+'</dd>' for v in values))
        if n.get("variants"): body.append('<dt>Variantes</dt>'+''.join('<dd>'+link(v)+'</dd>' for v in n["variants"]))
        body.append('</dl>')
        groups=collections.defaultdict(list)
        for direction,other,r in rel[id]: groups[nodes[other]["type"]].append((direction,other,r))
        body.append(f'<h2>Relações ({len(rel[id])})</h2>')
        for kind,relations in groups.items():
            body.append(f'<details><summary>{esc(labels.get(kind,kind))} · {len(relations)}</summary><div class="relation-list">')
            for direction,other,r in relations:
                meta=' · '.join(str(v) for v in (direction+' '+r["predicate"],r["status"],r.get("context")) if v)
                body.append('<article>'+node_link(other)+'<small>'+esc(meta)+'</small>'+sources(r.get("sources",[]))+'</article>')
            body.append('</div></details>')
        body.append(f'<details><summary>Afirmações documentais ({len(byclaim[id])})</summary>')
        for c in byclaim[id]:
            body.append(f'<article class="claim" id="{esc(c["id"])}"><strong>{esc(c["field"])}</strong> · {esc(c["status"])}<p>{link(c["value"])}</p>')
            for k in ("target","note","revision","documentedOn","id"):
                if k in c: body.append(f'<p><small>{esc(k)}: {esc(c[k])}</small></p>')
            body.append(sources(c.get("sourceIds",[])))
            if c.get("sources"): body.append('<p>'+ ' · '.join(link(v) for v in c["sources"])+'</p>')
            body.append('</article>')
        body.append('</details>')
        if byconf[id]:
            body.append('<h2>Conflitos documentais</h2>')
            for f in byconf[id]:
                body.append('<article class="claim"><strong>'+esc(f.get("status",""))+'</strong><p>'+esc(f.get("description",""))+'</p><p>'+esc(f.get("decision",""))+'</p><details><summary>Registro integral do conflito</summary><pre>'+esc(f)+'</pre></details></article>')
        meta=f'{label} — {typ}. {n["status"]}'
        noindex='' if path in indexable else '<meta name="robots" content="noindex,follow">'
        doc=f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(label)} · Japan</title><meta name="description" content="{esc(meta)}">{noindex}<link rel="canonical" href="{esc(url+path[1:])}"><link rel="stylesheet" href="{esc(prefix+"style.css")}"></head><body>{header}<main id="main" tabindex="-1">{"".join(body)}</main>{footer}</body></html>'
        write(out/path[1:],doc)
    require(len(list((out/"e").glob("*.html")))==4212 and all((out/p[1:]).is_file() for p in paths.values()),"route existence")
    require(read(out/"legacy.html")==read(REPO/"index.html"),"legacy changed")
    print(json.dumps({"status":"PASS","pages":4212,"relations":len(g["relations"]),"assertions":len(claims),"conflicts":len(g["conflicts"]),"output":str(out)},ensure_ascii=False))
if __name__=="__main__": main()
