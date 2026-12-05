#!/usr/bin/env python3
"""diagram: render a code-backed diagram spec, checking every box and arrow against the repo.

The agent writes a small JSON spec while tracing the code. This script:
  1. validates it: ids exist, every arrow has a verb, every box and arrow has
     evidence ("path/to/file.py:42"), and with --repo-root each cited file exists
     and the line is inside it;
  2. draws anything without good evidence dashed and lists it as "not confirmed";
  3. writes a page (Mermaid figure + evidence table; click a box to jump to its
     evidence) or, with --mermaid, the Mermaid text alone.

Spec types:
  flow      (architecture / data flow): groups, nodes, edges
  sequence  participants, messages
  state     states, transitions, initial, final

{"type": "flow", "title": "Upload path", "answer": "One sentence.", "direction": "LR",
 "groups": [{"id": "phone", "label": "Phone app"}],
 "nodes": [{"id": "rec", "label": "Recorder", "group": "phone", "kind": "client",
            "evidence": "apps/mobile/lib/recorder.dart:40"}],
 "edges": [{"from": "rec", "to": "api", "verb": "POSTs audio", "evidence": "apps/mobile/lib/api.dart:88",
            "async": false}]}
kind: service (default), client, store, queue, external, step, decision

Usage: diagram.py spec.json -o page.html [--repo-root .] [--mermaid] [--strict]
Exit 1 on spec errors; with --strict also when anything is unconfirmed.
"""
import argparse
import html
import json
import os
import re
import sys

MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"
KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "visual-explain", "assets", "page.css")
EVID = re.compile(r"^(?P<path>[^:]+?)(?::L?(?P<a>\d+)(?:-L?(?P<b>\d+))?)?$")
SHAPES = {"service": ("[", "]"), "client": ("([", "])"), "store": ("[(", ")]"), "queue": ("[[", "]]"),
          "external": ("{{", "}}"), "step": ("(", ")"), "decision": ("{", "}")}


def mid(x):
    return "n_" + re.sub(r"\W", "_", str(x))


def lab(x):
    return str(x).replace('"', "#quot;").replace("\n", " ")


class Checker:
    def __init__(self, root):
        self.root = os.path.abspath(root) if root else None
        self.lines = {}

    def check(self, ev):
        """Return (status, note): ok | unconfirmed | bad."""
        if not ev:
            return "unconfirmed", "no evidence given"
        m = EVID.match(str(ev).strip())
        if not m:
            return "bad", f"evidence {ev!r} is not path:line"
        if not self.root:
            return "ok", "not checked against files (no --repo-root)"
        path = os.path.normpath(os.path.join(self.root, m["path"]))
        if not path.startswith(self.root + os.sep) or not os.path.isfile(path):
            return "bad", f"{m['path']} not found under the repo root"
        if path not in self.lines:
            with open(path, encoding="utf-8", errors="replace") as f:
                self.lines[path] = sum(1 for _ in f)
        n = self.lines[path]
        for k in ("a", "b"):
            if m[k] and int(m[k]) > n:
                return "bad", f"{m['path']} has {n} lines; cited line {m[k]}"
        return "ok", ""


def validate(spec, chk):
    errs, rows = [], []
    t = spec.get("type", "flow")

    def ev(kind, name, e):
        st, note = chk.check(e)
        rows.append({"kind": kind, "name": name, "evidence": e or "", "status": st, "note": note})
        return st

    status = {}
    if t == "flow":
        ids = {n["id"] for n in spec.get("nodes", [])}
        gids = {g["id"] for g in spec.get("groups", [])}
        for n in spec.get("nodes", []):
            if n.get("group") and n["group"] not in gids:
                errs.append(f"node {n['id']}: unknown group {n['group']!r}")
            if n.get("kind", "service") not in SHAPES:
                errs.append(f"node {n['id']}: unknown kind {n.get('kind')!r}")
            status[("n", n["id"])] = ev("box", n.get("label", n["id"]), n.get("evidence"))
        for i, e in enumerate(spec.get("edges", [])):
            for end in ("from", "to"):
                if e.get(end) not in ids:
                    errs.append(f"edge {i + 1}: unknown {end} {e.get(end)!r}")
            if not e.get("verb"):
                errs.append(f"edge {i + 1} ({e.get('from')} -> {e.get('to')}): arrows need a verb")
            status[("e", i)] = ev("arrow", f"{e.get('from')} {e.get('verb', '')} {e.get('to')}", e.get("evidence"))
        if len(ids) > 30:
            errs.append(f"{len(ids)} boxes: split into smaller diagrams (aim for 15 or fewer)")
    elif t == "sequence":
        ids = {p["id"] for p in spec.get("participants", [])}
        for p in spec.get("participants", []):
            status[("n", p["id"])] = ev("participant", p.get("label", p["id"]), p.get("evidence"))
        for i, m in enumerate(spec.get("messages", [])):
            for end in ("from", "to"):
                if m.get(end) not in ids:
                    errs.append(f"message {i + 1}: unknown {end} {m.get(end)!r}")
            if not m.get("text"):
                errs.append(f"message {i + 1}: needs text")
            status[("e", i)] = ev("message", f"{m.get('from')} -> {m.get('to')}: {m.get('text', '')}", m.get("evidence"))
    elif t == "state":
        ids = {s["id"] for s in spec.get("states", [])}
        for s in spec.get("states", []):
            status[("n", s["id"])] = ev("state", s.get("label", s["id"]), s.get("evidence"))
        for i, tr in enumerate(spec.get("transitions", [])):
            for end in ("from", "to"):
                if tr.get(end) not in ids:
                    errs.append(f"transition {i + 1}: unknown {end} {tr.get(end)!r}")
            status[("e", i)] = ev("transition", f"{tr.get('from')} -> {tr.get('to')}: {tr.get('event', '')}", tr.get("evidence"))
        for s in [spec.get("initial")] + list(spec.get("final", [])):
            if s and s not in ids:
                errs.append(f"initial/final state {s!r} is not a state")
    else:
        errs.append(f"unknown type {t!r}: use flow, sequence or state")
    bad = [f"{r['kind']} '{r['name']}': {r['note']}" for r in rows if r["status"] == "bad"]
    return errs, bad, rows, status


def mermaid_flow(spec, status):
    out = [f"flowchart {spec.get('direction', 'LR')}"]
    groups = {g["id"]: g for g in spec.get("groups", [])}
    by_group = {}
    for n in spec.get("nodes", []):
        by_group.setdefault(n.get("group"), []).append(n)

    def node_line(n):
        a, b = SHAPES[n.get("kind", "service")]
        return f'{mid(n["id"])}{a}"{lab(n.get("label", n["id"]))}"{b}'
    for gid, ns in by_group.items():
        if gid:
            out.append(f'  subgraph {mid(gid)}["{lab(groups[gid].get("label", gid))}"]')
            out += ["    " + node_line(n) for n in ns]
            out.append("  end")
        else:
            out += ["  " + node_line(n) for n in ns]
    for i, e in enumerate(spec.get("edges", [])):
        weak = status[("e", i)] != "ok" or e.get("async")
        verb = lab(e.get("verb", "")) + ("" if status[("e", i)] == "ok" else " (not confirmed)")
        arrow = "-.->" if weak else "-->"
        out.append(f'  {mid(e["from"])} {arrow}|"{verb}"| {mid(e["to"])}')
    weak_nodes = [mid(n["id"]) for n in spec.get("nodes", []) if status[("n", n["id"])] != "ok"]
    out.append("  classDef unconfirmed stroke-dasharray: 5 4")
    if weak_nodes:
        out.append("  class " + ",".join(weak_nodes) + " unconfirmed")
    return "\n".join(out)


def mermaid_sequence(spec, status):
    out = ["sequenceDiagram"]
    for p in spec.get("participants", []):
        out.append(f'  participant {mid(p["id"])} as {lab(p.get("label", p["id"])).replace(";", ",")}')
    for i, m in enumerate(spec.get("messages", [])):
        arrow = "-->>" if m.get("reply") else ("-)" if m.get("async") else "->>")
        txt = lab(m.get("text", "")).replace(";", ",") + ("" if status[("e", i)] == "ok" else " (not confirmed)")
        out.append(f"  {mid(m['from'])}{arrow}{mid(m['to'])}: {txt}")
    return "\n".join(out)


def mermaid_state(spec, status):
    out = ["stateDiagram-v2"]
    for s in spec.get("states", []):
        out.append(f'  state "{lab(s.get("label", s["id"]))}" as {mid(s["id"])}')
    if spec.get("initial"):
        out.append(f"  [*] --> {mid(spec['initial'])}")
    for i, tr in enumerate(spec.get("transitions", [])):
        ev = lab(tr.get("event", "")).replace(":", " ") + ("" if status[("e", i)] == "ok" else " (not confirmed)")
        out.append(f"  {mid(tr['from'])} --> {mid(tr['to'])}" + (f": {ev}" if ev else ""))
    for f in spec.get("final", []):
        out.append(f"  {mid(f)} --> [*]")
    return "\n".join(out)


def page(spec, mm, rows):
    kit = open(KIT, encoding="utf-8").read() if os.path.exists(KIT) else ""
    ok = sum(r["status"] == "ok" for r in rows)
    tag = {"ok": "<span class='tag ok'>cited</span>", "unconfirmed": "<span class='tag warn'>not confirmed</span>",
           "bad": "<span class='tag bad'>bad citation</span>"}
    trs = "".join(f"<tr id='ev-{i}'><td>{html.escape(r['kind'])}</td><td>{html.escape(r['name'])}</td>"
                  f"<td class='mono'>{html.escape(r['evidence'])}</td><td>{tag[r['status']]}"
                  f"{(' <span class=muted>' + html.escape(r['note']) + '</span>') if r['note'] and r['status'] != 'ok' else ''}</td></tr>"
                  for i, r in enumerate(rows))
    node_rows = {}
    if spec.get("type", "flow") == "flow":
        for i, r in enumerate(rows):
            if r["kind"] == "box":
                n = next((n for n in spec["nodes"] if n.get("label", n["id"]) == r["name"]), None)
                if n:
                    node_rows[mid(n["id"])] = i
    title = spec.get("title", "Diagram")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><style>{kit}
#fig{{overflow:auto}} #fig svg{{max-width:100%;height:auto}} tr.flash td{{background:color-mix(in srgb,var(--accent) 18%,transparent)}}
#fig .node{{cursor:pointer}}</style></head><body>
<h1>{html.escape(title)}</h1>
<p class="answer">{html.escape(spec.get('answer', ''))}</p>
<figure><div id="fig"><pre class="mermaid">{html.escape(mm)}</pre></div>
<figcaption>{ok} of {len(rows)} boxes and arrows cite the code. Dashed means not confirmed in the code{'; click a box to see where it comes from' if node_rows else ''}.</figcaption></figure>
<h2>Evidence</h2>
<div class="table-wrap"><table class="data"><thead><tr><th>What</th><th>Name</th><th>Where in the code</th><th>Status</th></tr></thead><tbody>{trs}</tbody></table></div>
<script type="application/json" id="rows">{json.dumps(node_rows)}</script>
<script src="{MERMAID}"></script>
<script>
const ROWS=JSON.parse(document.getElementById('rows').textContent);
mermaid.initialize({{startOnLoad:false,securityLevel:'strict',theme:matchMedia('(prefers-color-scheme: dark)').matches?'dark':'neutral'}});
mermaid.run({{querySelector:'.mermaid'}}).then(()=>{{
  document.querySelectorAll('#fig .node').forEach(g=>{{
    const key=Object.keys(ROWS).find(k=>g.id.includes('-'+k+'-'));if(!key)return;
    g.addEventListener('click',()=>{{const tr=document.getElementById('ev-'+ROWS[key]);if(!tr)return;
      tr.scrollIntoView({{behavior:'smooth',block:'center'}});tr.classList.add('flash');setTimeout(()=>tr.classList.remove('flash'),1600)}});
  }});
}});
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("-o", "--out")
    ap.add_argument("--repo-root")
    ap.add_argument("--mermaid", action="store_true")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding="utf-8"))
    errs, bad, rows, status = validate(spec, Checker(a.repo_root))
    for e in errs:
        print("ERROR " + e, file=sys.stderr)
    for b in bad:
        print("BAD CITATION " + b, file=sys.stderr)
    if errs:  # the spec itself is broken: draw nothing
        sys.exit(1)
    t = spec.get("type", "flow")
    mm = {"flow": mermaid_flow, "sequence": mermaid_sequence, "state": mermaid_state}[t](spec, status)
    if a.mermaid or not a.out:
        print(mm)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(page(spec, mm, rows))
    weak = [r for r in rows if r["status"] != "ok"]
    print(f"{len(rows) - len(weak)} of {len(rows)} cited; {len(weak)} not confirmed or badly cited"
          + (f"; wrote {a.out}" if a.out else ""), file=sys.stderr)
    sys.exit(1 if bad or (a.strict and weak) else 0)


if __name__ == "__main__":
    main()
