#!/usr/bin/env python3
"""to_sidecar: turn a graphify graph.json into the .jarvis/code-graph.json sidecar.

The plugin's code-graph helpers (scripts/code_graph/: MEMORY.md project map,
CONTEXT.md routing table, HACK/FIXME ingest, treefile suggestions) read a
module-level sidecar. This writes one from graphify's symbol-level graph, so
project-scaffold and auto-project-sync work from the same map the agents use.

Sidecar shape (version 4): nodes are files ("module") and debt markers
("rationale"); edges are file-to-file imports/calls; layers group file paths
by a path-based guess (api, service, data, ui, infrastructure, test).

Usage: to_sidecar.py [project_root] [--graph graphify-out/graph.json] [--out .jarvis/code-graph.json]
"""
import argparse
import collections
import datetime
import json
import os
import re
import sys

IMPORTS = {"imports", "imports_from", "re_exports"}
CALLS = {"calls", "indirect_call", "uses", "inherits", "references"}
TAG = re.compile(r"^\W*(HACK|FIXME|XXX|TODO|BUG|NOTE)\b[\s:(\-]*(.*)$", re.I)
LAYER_RULES = [  # first match wins; checked against "/path/segments/" and the extension
    ("test", re.compile(r"(^|/)(tests?|__tests__|spec|e2e)(/|$)|(^|/)test_[^/]*$|_test\.[a-z]+$|\.(spec|test)\.[a-z]+$")),
    ("infrastructure", re.compile(r"(^|/)(\.github|infra|infrastructure|deploy|docker|ci|scripts?|config|configs|settings|middleware|terraform|k8s|helm)(/|$)|(^|/)(dockerfile|makefile)$|\.(ya?ml|toml|ini|cfg)$", re.I)),
    ("data", re.compile(r"(^|/)(models?|db|database|schema|schemas|migrations?|repositor(y|ies)|stores?|dao|entities)(/|$)|\.sql$")),
    ("api", re.compile(r"(^|/)(api|routes?|routers?|endpoints?|handlers?|controllers?|views?\.py|graphql|rpc)(/|$)|_routes?\.[a-z]+$|(^|/)(main|app|server)\.(py|ts|js|go)$")),
    ("ui", re.compile(r"(^|/)(ui|components?|screens?|widgets?|pages?|templates?|static|frontend|web|views|layouts?)(/|$)|\.(dart|tsx|jsx|vue|svelte|css|scss|html|swift|kt)$")),
]


def layer_of(path):
    p = path.lower()
    for name, rx in LAYER_RULES:
        if rx.search(p):
            return name
    return "service"


def line_of(loc):
    m = re.search(r"\d+", str(loc or ""))
    return int(m.group(0)) if m else None


def convert(graph, project):
    nodes = graph.get("nodes", [])
    file_of = {}
    comm_votes = collections.defaultdict(collections.Counter)
    rationale = []
    for n in nodes:
        f = (n.get("source_file") or "").replace("\\", "/").strip("/")
        if not f:
            continue
        file_of[n["id"]] = f
        if n.get("file_type") == "rationale":
            m = TAG.match(n.get("label") or "")
            if m:
                rationale.append({"id": "rationale:" + n["id"], "type": "rationale", "path": f,
                                  "name": m.group(1).upper(),
                                  "meta": {"tag": m.group(1).upper(), "text": m.group(2).strip()[:300],
                                           "line": line_of(n.get("source_location"))}})
            continue
        if n.get("community") is not None:
            comm_votes[f][n["community"]] += 1
    files = sorted(set(file_of.values()))
    modules = []
    for f in files:
        votes = comm_votes.get(f)
        modules.append({"id": "module:" + f, "type": "module", "path": f, "name": f.rsplit("/", 1)[-1],
                        "layer": layer_of(f), "community_id": votes.most_common(1)[0][0] if votes else -1})
    pair = {}
    for l in graph.get("links", []):
        rel = l.get("relation")
        if rel not in IMPORTS and rel not in CALLS:
            continue
        a, b = file_of.get(l["source"]), file_of.get(l["target"])
        if not a or not b or a == b:
            continue
        k = (a, b)
        e = pair.get(k)
        if not e:
            pair[k] = {"source": "module:" + a, "target": "module:" + b,
                       "type": "imports" if rel in IMPORTS else "calls", "weight": 1}
        else:
            e["weight"] += 1
            if rel in IMPORTS:
                e["type"] = "imports"
    layers = collections.defaultdict(list)
    for m in modules:
        layers[m["layer"]].append(m["path"])
    return {
        "version": 4,
        "project": project,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "source": "graphify",
        "built_at_commit": graph.get("built_at_commit"),
        "nodes": modules + rationale,
        "edges": list(pair.values()),
        "layers": dict(layers),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--graph")
    ap.add_argument("--out")
    ap.add_argument("--force", action="store_true",
                    help="overwrite a sidecar that another tool wrote")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    gpath = a.graph or os.path.join(root, "graphify-out", "graph.json")
    out = a.out or os.path.join(root, ".jarvis", "code-graph.json")
    if not os.path.exists(gpath):
        print(json.dumps({"status": "error", "message": f"no graph at {gpath}: run codemap.py build"}))
        return 1
    if os.path.exists(out) and not a.force:
        try:
            with open(out, encoding="utf-8") as f:
                owner = json.load(f).get("source")
        except (OSError, ValueError):
            owner = None
        if owner != "graphify":
            print(json.dumps({"status": "skipped", "action": "to_sidecar", "path": out,
                              "reason": "sidecar written by another tool; pass --force to replace"}))
            return 0
    with open(gpath, encoding="utf-8") as f:
        side = convert(json.load(f), os.path.basename(root))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(side, f)
    os.replace(tmp, out)
    mods = sum(1 for n in side["nodes"] if n["type"] == "module")
    print(json.dumps({"status": "ok", "action": "to_sidecar", "path": out, "modules": mods,
                      "edges": len(side["edges"]), "rationale": len(side["nodes"]) - mods}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
