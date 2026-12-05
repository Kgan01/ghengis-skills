#!/usr/bin/env python3
"""tour_page: render a code tour as an explorable page, checked against the code graph.

Input: a graphify graph.json and a tour.json the agent writes (schema below).
Output: one self-contained HTML page: the answer, a module map with the tour's
parts coloured, and a step-through of the stops (arrow keys work), each with its
real callers and callees pulled from the graph.

Every stop is checked: its file must be in the graph, and its symbol (if given)
must exist there. Problems are printed and the stop is marked "not found in code"
on the page rather than silently shown as fact.

tour.json:
{
  "title": "Repo tour",
  "answer": "One sentence on how the system hangs together.",
  "parts": [{"name": "API server", "layer": "API", "modules": ["apps/server"], "summary": "..."}],
  "stops": [{"title": "Request comes in", "file": "apps/server/main.py", "symbol": "create_app",
             "what": "...", "why": "..."}],
  "hazards": [{"symbol": "AgentMessage", "why": "most-connected type; changes ripple everywhere"}],
  "read_first": ["apps/server/main.py", "..."]
}

Usage: tour_page.py graph.json tour.json -o tour.html [--depth N]
"""
import argparse
import collections
import html
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAPVIEW = os.path.join(HERE, "..", "..", "code-map", "scripts", "mapview.py")
KIT = os.path.join(HERE, "..", "..", "visual-explain", "assets", "page.css")
D3 = "https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"
LAYER_COLORS = {"API": "#4f6d8a", "Service": "#7a5ea8", "Data": "#2f7d6b", "UI": "#b5652b",
                "Infrastructure": "#6b6b66", "Test": "#a0893a", "Other": "#8a4f6d"}
CALLISH = {"calls", "indirect_call", "uses", "inherits", "references"}


def load_mapview():
    spec = importlib.util.spec_from_file_location("mapview", MAPVIEW)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def norm(p):
    return (p or "").replace("\\", "/").strip("/")


def resolve_stops(graph, tour):
    nodes = graph.get("nodes", [])
    by_file = collections.defaultdict(list)
    for n in nodes:
        by_file[norm(n.get("source_file"))].append(n)
    out_e = collections.defaultdict(list)
    in_e = collections.defaultdict(list)
    for l in graph.get("links", []):
        if l.get("relation") in CALLISH:
            out_e[l["source"]].append(l["target"])
            in_e[l["target"]].append(l["source"])
    ids = {n["id"]: n for n in nodes}
    problems, stops = [], []

    def brief(i):
        n = ids.get(i, {})
        return [n.get("label", i), norm(n.get("source_file")), n.get("source_location") or ""]

    for k, s in enumerate(tour.get("stops", []), 1):
        f = norm(s.get("file"))
        st = dict(s, found=True, line="", callers=[], callees=[])
        cand = by_file.get(f, [])
        if not cand:
            st["found"] = False
            problems.append(f"stop {k}: file {f!r} is not in the graph")
        elif s.get("symbol"):
            sym = s["symbol"]
            hit = [n for n in cand if n.get("label") in (sym, sym + "()", "." + sym, "." + sym + "()")]
            if not hit:
                st["found"] = False
                problems.append(f"stop {k}: symbol {sym!r} not found in {f}")
            else:
                n = hit[0]
                st["line"] = n.get("source_location") or ""
                st["callers"] = [brief(i) for i in dict.fromkeys(in_e.get(n["id"], []))][:12]
                st["callees"] = [brief(i) for i in dict.fromkeys(out_e.get(n["id"], []))][:12]
        stops.append(st)
    for h in tour.get("hazards", []):
        sym = h.get("symbol")
        if sym and not any(n.get("label") in (sym, sym + "()") for n in nodes):
            problems.append(f"hazard {sym!r} not found in the graph")
    return stops, problems


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title><style>__KIT__
.layout{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:16px;align-items:start}
@media (max-width:860px){.layout{grid-template-columns:1fr}}
#map{height:430px;padding:0}#map svg{width:100%;height:100%;display:block}
#map circle{stroke:var(--bg);stroke-width:1.5;fill-opacity:.85}#map circle.on{stroke:var(--fg);stroke-width:3.5}
#map line{stroke:var(--line);stroke-opacity:.9}#map text{font-size:10px;fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:3px;pointer-events:none}
.stopnav{display:flex;gap:8px;align-items:center;margin-bottom:8px}
.stopnav button{font:inherit;border:1px solid var(--line);background:var(--panel);color:var(--fg);border-radius:8px;padding:4px 12px;cursor:pointer}
.dots{display:flex;gap:4px;flex-wrap:wrap}.dots span{width:22px;height:22px;border-radius:50%;border:1px solid var(--line);font-size:11px;display:grid;place-items:center;cursor:pointer}
.dots span.on{background:var(--accent);color:var(--bg);border-color:var(--accent)}
.legend span{display:inline-block;margin-right:12px;font-size:.85rem}.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px;vertical-align:middle}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:10px}.cols ul{list-style:none;padding:0;margin:0;font-size:.85rem}.cols li{padding:2px 0;border-bottom:1px solid var(--line);word-break:break-all}
.copy{font:12px var(--font);margin-left:6px;border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:6px;cursor:pointer}
</style></head><body>
<h1>__TITLE__</h1><p class="answer">__ANSWER__</p>
<div class="layout">
<figure><div id="map" class="card"></div><figcaption>Modules sized by how much code they hold; colour shows which part of the tour they belong to; the ringed module holds the current stop.</figcaption><div class="legend" id="legend"></div></figure>
<section class="card" id="stop" aria-live="polite"></section>
</div>
<h2>The parts</h2><div class="grid-2" id="parts"></div>
<h2>Where changes ripple</h2><div class="table-wrap"><table class="data" id="hazards"><thead><tr><th>Symbol</th><th>Why care</th></tr></thead><tbody></tbody></table></div>
<h2>Read first</h2><ol class="steps" id="readfirst"></ol>
<p class="muted">Built from the code graph at __COMMIT__. Stops marked "not found in code" did not match the graph and should be checked.</p>
<script type="application/json" id="data">__DATA__</script>
<script src="__D3__"></script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);
const el=(t,x,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e};
const modPart={};D.parts.forEach((p,i)=>(p.modules||[]).forEach(m=>modPart[m]=i));
const partOf=id=>{if(id in modPart)return modPart[id];let best=-1,len=-1;for(const m in modPart){if((id===m||id.startsWith(m+'/')||m.startsWith(id+'/'))&&m.length>len){best=modPart[m];len=m.length}}return best};
const colorOf=i=>i<0?'var(--line)':(D.colors[D.parts[i].layer]||D.colors.Other);
const lg=document.getElementById('legend');D.parts.forEach((p,i)=>{const s=el('span');const dot=el('i');dot.style.background=colorOf(i);s.append(dot,p.name+' ('+(p.layer||'Other')+')');lg.append(s)});
const W=document.getElementById('map').clientWidth||600,H=430;
const svg=d3.select('#map').append('svg').attr('viewBox',[0,0,W,H]),g=svg.append('g');
svg.call(d3.zoom().scaleExtent([.3,5]).on('zoom',e=>g.attr('transform',e.transform)));
const r=d3.scaleSqrt().domain([1,d3.max(D.mods,d=>d.size)||1]).range([4,30]);
const lk=g.append('g').selectAll('line').data(D.edges).join('line');
const nd=g.append('g').selectAll('g').data(D.mods).join('g');
nd.append('circle').attr('r',d=>r(d.size)).attr('fill',d=>colorOf(partOf(d.id)));
nd.append('text').attr('dy',d=>r(d.size)+10).attr('text-anchor','middle').text(d=>partOf(d.id)>=0?d.id.split('/').pop():'');
nd.append('title').text(d=>d.id+' · '+d.size+' symbols');
d3.forceSimulation(D.mods).force('link',d3.forceLink(D.edges).id(d=>d.id).strength(.08)).force('charge',d3.forceManyBody().strength(-90))
 .force('center',d3.forceCenter(W/2,H/2)).force('collide',d3.forceCollide(d=>r(d.size)+3))
 .on('tick',()=>{lk.attr('x1',e=>e.source.x).attr('y1',e=>e.source.y).attr('x2',e=>e.target.x).attr('y2',e=>e.target.y);nd.attr('transform',d=>`translate(${d.x},${d.y})`)});
const modOfFile=f=>{let best=null;D.mods.forEach(m=>{if((f+'/').startsWith(m.id+'/')||(m.id==='(root)'&&!f.includes('/'))){if(!best||m.id.length>best.length)best=m.id}});return best};
let cur=0;
function show(i){cur=Math.max(0,Math.min(D.stops.length-1,i));const s=D.stops[cur],box=document.getElementById('stop');box.replaceChildren();
 const nav=el('div',null,'stopnav');const prev=el('button','← Prev'),next=el('button','Next →');prev.onclick=()=>show(cur-1);next.onclick=()=>show(cur+1);
 const dots=el('div',null,'dots');D.stops.forEach((_,k)=>{const d=el('span',String(k+1));if(k===cur)d.classList.add('on');d.onclick=()=>show(k);dots.append(d)});
 nav.append(prev,dots,next);box.append(nav,el('h2',(cur+1)+'. '+s.title));
 const loc=el('div',null,'mono');loc.append(el('span',s.file+(s.line?':'+s.line:'')+(s.symbol?'  '+s.symbol:'')));
 if(!s.found){const t=el('span',' not found in code','tag warn');loc.append(' ',t)}box.append(loc);
 if(s.what)box.append(el('p',s.what));if(s.why)box.append(el('p',s.why,'muted'));
 if(s.callers.length||s.callees.length){const c=el('div',null,'cols');[['Called by',s.callers],['Calls',s.callees]].forEach(([h,list])=>{const d=el('div');d.append(el('h3',h));const u=el('ul');list.forEach(x=>u.append(el('li',x[0]+'  '+x[1].split('/').pop()+' '+x[2])));if(!list.length)u.append(el('li','none in the graph','muted'));d.append(u);c.append(d)});box.append(c)}
 if(s.symbol){const cmd='graphify callers '+s.symbol;const p=el('p',null,'mono');p.append(el('code',cmd));const b=el('button','Copy','copy');b.onclick=()=>navigator.clipboard&&navigator.clipboard.writeText(cmd);p.append(b);box.append(p)}
 const m=modOfFile(s.file);nd.select('circle').classed('on',d=>d.id===m)}
document.addEventListener('keydown',e=>{if(e.key==='ArrowRight')show(cur+1);if(e.key==='ArrowLeft')show(cur-1)});
const parts=document.getElementById('parts');D.parts.forEach((p,i)=>{const c=el('div',null,'card');const h=el('h3',p.name);const dot=el('i');dot.style.cssText='display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;background:'+colorOf(i);h.prepend(dot);c.append(h,el('div',(p.layer||'Other')+' · '+(p.modules||[]).join(', '),'muted mono'),el('p',p.summary||''));parts.append(c)});
const hz=document.querySelector('#hazards tbody');D.hazards.forEach(h=>{const tr=el('tr');tr.append(el('td',h.symbol,'mono'),el('td',h.why||''));hz.append(tr)});
const rf=document.getElementById('readfirst');D.read_first.forEach(f=>rf.append(el('li',f,'mono')));
if(D.stops.length)show(0);
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("graph")
    ap.add_argument("tour")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--depth", type=int, default=0)
    ap.add_argument("--top", type=int, default=60)
    a = ap.parse_args()
    graph = json.load(open(a.graph, encoding="utf-8"))
    tour = json.load(open(a.tour, encoding="utf-8"))
    mv = load_mapview()
    depth = a.depth or mv.auto_depth(graph, a.top)
    mods, edges = mv.build(graph, depth, a.top)
    stops, problems = resolve_stops(graph, tour)
    data = {"mods": [{"id": m["id"], "size": m["size"]} for m in mods],
            "edges": [{"source": e["source"], "target": e["target"]} for e in edges],
            "parts": tour.get("parts", []), "stops": stops, "hazards": tour.get("hazards", []),
            "read_first": tour.get("read_first", []), "colors": LAYER_COLORS}
    kit = open(KIT, encoding="utf-8").read() if os.path.exists(KIT) else ""
    title = tour.get("title", "Code tour")
    page = (PAGE.replace("__KIT__", kit).replace("__TITLE__", html.escape(title))
            .replace("__ANSWER__", html.escape(tour.get("answer", "")))
            .replace("__COMMIT__", html.escape(str(graph.get("built_at_commit") or "unknown")[:8]))
            .replace("__D3__", D3).replace("__DATA__", json.dumps(data).replace("</", "<\\/")))
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    for p in problems:
        print("CHECK " + p, file=sys.stderr)
    print(f"wrote {a.out}: {len(stops)} stops ({sum(s['found'] for s in stops)} matched the code), "
          f"{len(tour.get('parts', []))} parts", file=sys.stderr)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
