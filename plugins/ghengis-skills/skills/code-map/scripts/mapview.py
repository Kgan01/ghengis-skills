#!/usr/bin/env python3
"""mapview: turn a graphify graph.json into one human-sized, self-contained map page.

Modules are folders cut at --depth path levels. Circle size = symbols in the module,
line weight = calls/imports/uses/inherits/references between modules. If
graphify-out/trail.jsonl exists next to the graph, modules agents touched recently glow.

Usage: mapview.py graph.json -o map.html [--depth N (default: auto)] [--top 60] [--title NAME]
"""
import argparse
import collections
import html
import json
import os
import time

REL = {"calls", "imports", "imports_from", "uses", "inherits", "references", "indirect_call"}
D3 = "https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"


def module_of(path, depth):
    if not path:
        return None
    parts = path.replace("\\", "/").strip("/").split("/")[:-1]
    return "/".join(parts[:depth]) if parts else "(root)"


def load_trail(path, mods, depth, days):
    heat = collections.Counter()
    if not os.path.exists(path):
        return heat, 0
    cutoff = time.time() - days * 86400
    n = 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("ts", 0) < cutoff:
                continue
            t = str(r.get("target", ""))
            if r.get("tool") == "Grep" and not os.path.splitext(t)[1]:
                t = t.rstrip("/") + "/_"  # a searched folder, not a file
            m = module_of(t, depth) if r.get("tool") != "map" else None
            if m in mods:
                heat[m] += 1
                n += 1
            elif r.get("tool") == "map":
                for key in mods:  # a graphify command naming a path inside a module
                    if key != "(root)" and key in t:
                        heat[key] += 1
                        n += 1
                        break
    return heat, n


def auto_depth(graph, top):
    """Smallest folder depth that gives a readable number of modules (about 25 to top)."""
    files = {n.get("source_file") for n in graph.get("nodes", []) if n.get("file_type") in (None, "code")}
    files.discard(None)
    best = 1
    for d in range(1, 8):
        count = len({module_of(f, d) for f in files})
        best = d
        if count >= min(25, top):
            break
    return best


def build(graph, depth, top):
    nodes = {n["id"]: n for n in graph.get("nodes", [])}
    deg = collections.Counter()
    for l in graph.get("links", []):
        deg[l["source"]] += 1
        deg[l["target"]] += 1
    mod_syms = collections.defaultdict(list)
    mod_files = collections.defaultdict(collections.Counter)
    node_mod = {}
    for nid, n in nodes.items():
        if n.get("file_type") not in (None, "code"):
            continue
        m = module_of(n.get("source_file"), depth)
        if not m:
            continue
        node_mod[nid] = m
        mod_syms[m].append(nid)
        mod_files[m][n["source_file"]] += 1
    keep = set(sorted(mod_syms, key=lambda m: -len(mod_syms[m]))[:top])
    w = collections.Counter()
    for l in graph.get("links", []):
        if l.get("relation") not in REL:
            continue
        a, b = node_mod.get(l["source"]), node_mod.get(l["target"])
        if a and b and a != b and a in keep and b in keep:
            w[tuple(sorted((a, b)))] += 1
    mods = []
    for m in keep:
        syms = sorted(mod_syms[m], key=lambda i: -deg[i])[:12]
        mods.append({
            "id": m,
            "size": len(mod_syms[m]),
            "files": [[f, c] for f, c in mod_files[m].most_common(15)],
            "nfiles": len(mod_files[m]),
            "top": [[nodes[i].get("label", i), nodes[i].get("source_file", ""),
                     nodes[i].get("source_location", ""), deg[i]] for i in syms],
        })
    edges = [{"source": a, "target": b, "w": c} for (a, b), c in w.most_common(400)]
    return mods, edges


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ code map</title>
<style>
:root{--bg:#fafaf7;--fg:#1c1c1a;--muted:#6b6b66;--panel:#ffffff;--line:#d8d6cf;--node:#4f6d8a;--hot:#d9822b;--edge:#9aa3ab}
@media (prefers-color-scheme:dark){:root{--bg:#16171a;--fg:#e8e6e1;--muted:#9a978f;--panel:#1f2125;--line:#33363c;--node:#7fa3c4;--hot:#f0a24b;--edge:#59616b}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--fg);display:flex;height:100vh}
#main{flex:1;position:relative;min-width:0}svg{width:100%;height:100%;display:block}
header{position:absolute;top:12px;left:16px;right:16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;pointer-events:none}
header>*{pointer-events:auto}h1{font-size:16px;margin:0}.meta{color:var(--muted);font-size:12px}
input{font:inherit;padding:6px 10px;border:1px solid var(--line);border-radius:8px;background:var(--panel);color:var(--fg);width:220px}
label{font-size:12px;color:var(--muted)}aside{width:340px;max-width:45vw;border-left:1px solid var(--line);background:var(--panel);overflow:auto;padding:16px}
aside h2{font-size:15px;margin:0 0 4px;word-break:break-all}aside h3{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);margin:16px 0 6px}
ul{list-style:none;padding:0;margin:0}li{padding:3px 0;border-bottom:1px solid var(--line);font-size:13px;word-break:break-all}
code{font:12px ui-monospace,SFMono-Regular,Menlo,monospace}.cmd{display:flex;gap:6px;align-items:center;margin:4px 0}
.cmd code{flex:1;background:var(--bg);padding:4px 6px;border-radius:6px;overflow:auto;white-space:nowrap}
button{font:12px system-ui;border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:6px;padding:3px 8px;cursor:pointer}
.n circle{fill:var(--node);fill-opacity:.85;stroke:var(--bg);stroke-width:1.5;cursor:pointer}
.n.hot circle{stroke:var(--hot);stroke-width:4}.n.dim{opacity:.15}.n.sel circle{stroke:var(--fg);stroke-width:3}
.n text{font-size:11px;fill:var(--fg);pointer-events:none;paint-order:stroke;stroke:var(--bg);stroke-width:3px}
line{stroke:var(--edge);stroke-opacity:.5}.legend{position:absolute;bottom:12px;left:16px;font-size:12px;color:var(--muted)}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;vertical-align:middle;margin:0 4px 0 10px}
@media (max-width:720px){body{flex-direction:column}aside{width:auto;max-width:none;height:40vh;border-left:0;border-top:1px solid var(--line)}}
</style></head><body>
<div id="main"><header><h1>__TITLE__</h1><span class="meta">__META__</span>
<input id="q" placeholder="Find a module or symbol" aria-label="Search">
<label><input type="checkbox" id="trail" checked> agent trail</label></header>
<svg id="svg" role="img" aria-label="Module map"></svg>
<div class="legend"><span class="dot" style="background:var(--node)"></span>module (size = symbols)<span class="dot" style="border:3px solid var(--hot)"></span>agents looked here recently</div></div>
<aside id="side"><h2>Pick a module</h2><p class="meta">Click a circle to see its files, its busiest symbols and commands to explore it. Lines show calls and imports between modules.</p></aside>
<script type="application/json" id="data">__DATA__</script>
<script src="__D3__"></script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);
const svg=d3.select('#svg'),g=svg.append('g');
svg.call(d3.zoom().scaleExtent([.2,6]).on('zoom',e=>g.attr('transform',e.transform)));
const W=()=>document.getElementById('main').clientWidth,H=()=>document.getElementById('main').clientHeight;
const r=d3.scaleSqrt().domain([1,d3.max(D.mods,d=>d.size)||1]).range([5,38]);
const maxW=d3.max(D.edges,e=>e.w)||1,maxHeat=d3.max(D.mods,d=>D.heat[d.id]||0)||1;
const link=g.append('g').selectAll('line').data(D.edges).join('line').attr('stroke-width',e=>.5+3*Math.sqrt(e.w/maxW));
const node=g.append('g').selectAll('g').data(D.mods).join('g').attr('class','n');
node.append('circle').attr('r',d=>r(d.size));
node.append('text').attr('dy',d=>r(d.size)+12).attr('text-anchor','middle').text(d=>d.id.split('/').slice(-1)[0]||d.id);
node.append('title').text(d=>d.id+' · '+d.size+' symbols'+(D.heat[d.id]?' · agents: '+D.heat[d.id]:''));
function paintTrail(on){node.classed('hot',d=>on&&(D.heat[d.id]||0)>0).select('circle').style('stroke-width',d=>on&&D.heat[d.id]?2+5*(D.heat[d.id]/maxHeat):null);}
paintTrail(true);document.getElementById('trail').onchange=e=>paintTrail(e.target.checked);
const sim=d3.forceSimulation(D.mods).force('link',d3.forceLink(D.edges).id(d=>d.id).strength(e=>.05+.25*e.w/maxW))
 .force('charge',d3.forceManyBody().strength(-180)).force('center',d3.forceCenter(W()/2,H()/2)).force('collide',d3.forceCollide(d=>r(d.size)+6))
 .on('tick',()=>{link.attr('x1',e=>e.source.x).attr('y1',e=>e.source.y).attr('x2',e=>e.target.x).attr('y2',e=>e.target.y);node.attr('transform',d=>`translate(${d.x},${d.y})`);});
node.call(d3.drag().on('start',(e,d)=>{if(!e.active)sim.alphaTarget(.2).restart();d.fx=d.x;d.fy=d.y}).on('drag',(e,d)=>{d.fx=e.x;d.fy=e.y}).on('end',(e,d)=>{if(!e.active)sim.alphaTarget(0);d.fx=null;d.fy=null}));
function el(t,txt,c){const e=document.createElement(t);if(txt!=null)e.textContent=txt;if(c)e.className=c;return e}
function cmd(s){const d=el('div',null,'cmd');d.append(el('code',s));const b=el('button','Copy');b.onclick=()=>navigator.clipboard&&navigator.clipboard.writeText(s).then(()=>{b.textContent='Copied';setTimeout(()=>b.textContent='Copy',1200)});d.append(b);return d}
function show(d){node.classed('sel',x=>x===d);const s=document.getElementById('side');s.replaceChildren();
 s.append(el('h2',d.id),el('div',d.size+' symbols in '+d.nfiles+' files'+(D.heat[d.id]?' · agents looked here '+D.heat[d.id]+' times':''),'meta'));
 s.append(el('h3','Busiest symbols'));const u=el('ul');d.top.forEach(t=>{const li=el('li');li.append(el('code',t[0]),el('span',' '+t[1].split('/').pop()+' '+t[2]+' · '+t[3]+' links','meta'));u.append(li)});s.append(u);
 s.append(el('h3','Files'));const f=el('ul');d.files.forEach(x=>f.append(el('li',x[0]+'  ('+x[1]+')')));s.append(f);
 s.append(el('h3','Explore'));if(d.top[0])s.append(cmd('graphify callers '+d.top[0][0]),cmd('graphify def '+d.top[0][0]));if(d.files[0])s.append(cmd('graphify outline '+d.files[0][0]));
 const nb=D.edges.filter(e=>e.source===d||e.target===d).sort((a,b)=>b.w-a.w).slice(0,8);if(nb.length){s.append(el('h3','Talks most to'));const n=el('ul');nb.forEach(e=>{const o=e.source===d?e.target:e.source;n.append(el('li',o.id+'  ('+e.w+')'))});s.append(n)}}
node.on('click',(e,d)=>show(d));
document.getElementById('q').oninput=e=>{const q=e.target.value.trim().toLowerCase();node.classed('dim',d=>q&&!(d.id.toLowerCase().includes(q)||d.top.some(t=>t[0].toLowerCase().includes(q))||d.files.some(f=>f[0].toLowerCase().includes(q))))};
</script></body></html>
"""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("graph")
    p.add_argument("-o", "--out", default=None)
    p.add_argument("--depth", type=int, default=0, help="folder levels per module; 0 = pick automatically")
    p.add_argument("--top", type=int, default=60)
    p.add_argument("--title", default=None)
    p.add_argument("--trail-days", type=int, default=7)
    a = p.parse_args()
    with open(a.graph, encoding="utf-8") as f:
        graph = json.load(f)
    depth = a.depth or auto_depth(graph, a.top)
    mods, edges = build(graph, depth, a.top)
    gdir = os.path.dirname(os.path.abspath(a.graph))
    heat, n = load_trail(os.path.join(gdir, "trail.jsonl"), {m["id"] for m in mods}, depth, a.trail_days)
    title = a.title or os.path.basename(os.path.dirname(gdir)) or "repo"
    commit = str(graph.get("built_at_commit") or "")[:8]
    meta = f"{len(graph.get('nodes', []))} symbols · {len(mods)} modules shown" + \
           (f" · built at {commit}" if commit else "") + (f" · {n} agent lookups in {a.trail_days}d" if n else "")
    data = json.dumps({"mods": mods, "edges": edges, "heat": dict(heat)}).replace("</", "<\\/")
    page = (PAGE.replace("__TITLE__", html.escape(title)).replace("__META__", html.escape(meta))
            .replace("__D3__", D3).replace("__DATA__", data))
    out = a.out or os.path.join(gdir, "map.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {out} ({len(mods)} modules, {len(edges)} links, {len(page)//1024} KB)")


if __name__ == "__main__":
    main()
