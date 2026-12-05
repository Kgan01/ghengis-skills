#!/usr/bin/env python3
"""codemap: thin, safe wrapper around graphify for the code-map skill.

Subcommands:
  build [--label ollama] [path]   build graph + communities (no hosted model by default)
  status [path]                   is graphify-out/graph.json current with git HEAD?
  ask "<question>" [--budget N]   graphify query with a hard token budget
  view [path] [--depth N]         write graphify-out/map.html via mapview.py
  install [path]                  graphify claude install + portable paths + trail hook
  refresh [path]                  update graph, rewrite .jarvis/code-graph.json and the live map;
                                  prints one JSON line; skips (exit 0) if graphify is missing
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = "graphify-out"


def need_graphify():
    if not shutil.which("graphify"):
        sys.exit("graphify not found. Install it with: uv tool install \"graphifyy[sql]\" "
                 "(ask the human first if this is their machine)")


def run(cmd, cwd, env=None):
    print("$ " + " ".join(cmd), file=sys.stderr)
    return subprocess.run(cmd, cwd=cwd, env=env).returncode


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def cmd_build(a):
    need_graphify()
    root = Path(a.path).resolve()
    env = dict(os.environ)
    if a.label:
        env["GRAPHIFY_BACKEND"] = a.label
    else:
        env.setdefault("GRAPHIFY_BACKEND", "none")
    rc = run(["graphify", "."], root, env) or run(["graphify", "cluster-only", "."], root, env)
    if rc == 0 and a.label:
        rc = run(["graphify", "label", "--backend", a.label], root, env)
    ensure_gitignore(root)
    return rc


def cmd_status(a):
    root = Path(a.path).resolve()
    gj = root / OUT / "graph.json"
    if not gj.exists():
        print("no map: run `codemap.py build`")
        return 2
    with open(gj, encoding="utf-8") as f:
        built = json.load(f).get("built_at_commit")
    head = git(root, "rev-parse", "HEAD")
    if not head:
        print("map exists; not a git repo, freshness unknown")
        return 0
    dirty = git(root, "status", "--porcelain") or ""
    skip = (OUT, ".claude/", ".gitignore", ".graphifyignore", "CLAUDE.md")
    dirty_n = len([l for l in dirty.splitlines() if l and not l[3:].strip('"').startswith(skip)])
    if built == head and dirty_n == 0:
        print(f"fresh: built at {head[:8]}")
        return 0
    changed = 0
    if built and built != head:
        diff = git(root, "diff", "--name-only", built, head)
        changed = len(diff.splitlines()) if diff is not None else -1
    parts = []
    if built != head:
        parts.append(f"built at {str(built)[:8]}, HEAD {head[:8]}"
                     + (f", {changed} files changed" if changed >= 0 else ", base commit missing"))
    if dirty_n:
        parts.append(f"{dirty_n} uncommitted files")
    print("stale: " + "; ".join(parts) + ". Run `graphify update .`")
    return 1


def cmd_ask(a):
    need_graphify()
    r = subprocess.run(["graphify", "query", a.question, "--budget", str(a.budget)],
                       cwd=Path(a.path).resolve(), capture_output=True, text=True)
    out = r.stdout
    limit = a.budget * 4  # rough chars-per-token ceiling, belt and braces
    if len(out) > limit:
        out = out[:limit].rsplit("\n", 1)[0] + f"\n[cut at ~{a.budget} tokens; raise --budget if needed]\n"
    sys.stdout.write(out)
    if r.returncode:
        sys.stderr.write(r.stderr)
    return r.returncode


def cmd_view(a):
    root = Path(a.path).resolve()
    return run([sys.executable, str(HERE / "mapview.py"), str(root / OUT / "graph.json"),
                "-o", str(root / OUT / "map.html"), "--depth", str(a.depth)], root)


def ensure_gitignore(root, entry=OUT + "/"):
    gi = root / ".gitignore"
    if not (root / ".git").exists():
        return
    if git(root, "ls-files", "--error-unmatch", entry.rstrip("/")) is not None:
        return  # the project tracks it on purpose; leave that choice alone
    text = gi.read_text(encoding="utf-8") if gi.exists() else ""
    want = entry.rstrip("/")
    if not any(l.strip().rstrip("/") in (want, want.split("/")[0]) for l in text.splitlines()):
        with open(gi, "a", encoding="utf-8") as f:
            f.write(("" if text.endswith("\n") or not text else "\n") + entry + "\n")


def portable(cmd):
    """Replace an absolute path to the graphify binary with the bare command."""
    parts = cmd.split(" ", 1)
    if parts and parts[0].endswith("/graphify"):
        return "graphify" + (" " + parts[1] if len(parts) > 1 else "")
    return cmd


def ensure_graphifyignore(root):
    """Keep agent plumbing (hooks, docs, the sidecar) out of the map of the project's own code."""
    gi = root / ".graphifyignore"
    text = gi.read_text(encoding="utf-8") if gi.exists() else ""
    have = {l.strip().rstrip("/") for l in text.splitlines()}
    add = [e for e in (".claude/", ".jarvis/") if e.rstrip("/") not in have]
    if add:
        with open(gi, "a", encoding="utf-8") as f:
            f.write(("" if text.endswith("\n") or not text else "\n") + "\n".join(add) + "\n")


DOC = ".claude/docs/code-graph.md"
DOC_HEAD = """# Code map

<!-- Written by the code-map skill (codemap.py install); re-running install rewrites this file. -->

- **Live map:** open `graphify-out/map.html` in a browser. It shows the modules, how they connect, and
  which files agents read in the last week. `codemap.py refresh` and every auto-project-sync rebuild it.
- **Is it current?** `codemap.py status`. If it says stale, run `graphify update .` before trusting it.
- **After editing code:** `graphify update .` (seconds, no model cost).
- **INFERRED edges** are guesses; confirm them in the source before you rely on one.

"""


def move_rules_to_agents(root):
    """graphify writes its rules into CLAUDE.md. In a project whose CLAUDE.md just points at AGENTS.md,
    move them to .claude/docs/code-graph.md and include that from AGENTS.md, so every model reads them."""
    claude, agents = root / "CLAUDE.md", root / "AGENTS.md"
    if not (claude.exists() and agents.exists()):
        return False
    text = claude.read_text(encoding="utf-8")
    if "@AGENTS.md" not in text:
        return False
    m = re.search(r"(?ms)^## graphify[ \t]*\n.*?(?=^## |\Z)", text)
    if m:
        body = m.group(0).split("\n", 1)[1].strip()
        claude.write_text((text[:m.start()] + text[m.end():]).rstrip() + "\n", encoding="utf-8")
        doc = root / DOC
        doc.parent.mkdir(parents=True, exist_ok=True)
        doc.write_text(DOC_HEAD + "## Rules from graphify\n\n" + body + "\n", encoding="utf-8")
    if not (root / DOC).exists():
        return False
    inc = "@" + DOC
    lines = agents.read_text(encoding="utf-8").splitlines()
    if any(l.strip() == inc for l in lines):
        return True
    try:
        start = next(i for i, l in enumerate(lines) if l.strip().lower() == "## documentation")
        end = next((j for j in range(start + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
        ats = [j for j in range(start + 1, end) if lines[j].strip().startswith("@")]
        if ats:
            lines.insert(ats[-1] + 1, inc)
        else:
            lines[start + 1:start + 1] = ["", inc] + ([""] if start + 1 < len(lines) and lines[start + 1].strip() else [])
    except StopIteration:
        lines += ["", "## Code map", "", inc]
    agents.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return True


def cmd_install(a):
    need_graphify()
    root = Path(a.path).resolve()
    rc = run(["graphify", "claude", "install"], root)
    if rc:
        return rc
    settings = root / ".claude" / "settings.json"
    data = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
    hooks = data.setdefault("hooks", {})
    for groups in hooks.values():
        for g in groups:
            for h in g.get("hooks", []):
                if "command" in h:
                    h["command"] = portable(h["command"])
    hook_dir = root / ".claude" / "hooks"
    hook_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(HERE / "trail.py", hook_dir / "graphify_trail.py")
    trail_cmd = "python3 .claude/hooks/graphify_trail.py || python .claude/hooks/graphify_trail.py"
    post = hooks.setdefault("PostToolUse", [])
    if not any(trail_cmd == h.get("command") for g in post for h in g.get("hooks", [])):
        post.append({"matcher": "Read|Grep|Bash", "hooks": [{"type": "command", "command": trail_cmd}]})
    settings.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    ensure_gitignore(root)
    ensure_graphifyignore(root)
    shared = move_rules_to_agents(root)
    print("installed: graphify hooks (portable), trail hook, .gitignore entry"
          + (", rules in " + DOC + " (included from AGENTS.md)" if shared else ""))
    return 0


def cmd_refresh(a):
    """Bring graph, sidecar and live map up to date. Used by project-scaffold and
    auto-project-sync, so it never fails the caller for a missing tool."""
    root = Path(a.path).resolve()
    status = {"action": "refresh", "path": str(root)}
    if not shutil.which("graphify"):
        status.update(status="skipped", reason="graphify not installed")
        print(json.dumps(status))
        return 0
    gj = root / OUT / "graph.json"
    env = dict(os.environ)
    env.setdefault("GRAPHIFY_BACKEND", "none")
    quiet = dict(cwd=root, env=env, stdout=sys.stderr)
    if gj.exists():
        status["graph"] = "updated"
        rc = subprocess.run(["graphify", "update", "."], **quiet).returncode
    else:
        status["graph"] = "built"
        rc = (subprocess.run(["graphify", "."], **quiet).returncode
              or subprocess.run(["graphify", "cluster-only", "."], **quiet).returncode)
        ensure_gitignore(root)
    if rc or not gj.exists():
        status.update(status="error", step="graph", rc=rc)
        print(json.dumps(status))
        return 1
    steps = []
    if not a.no_sidecar:
        steps.append(("sidecar", [sys.executable, str(HERE / "to_sidecar.py"), str(root)]))
    if not a.no_view:
        steps.append(("map", [sys.executable, str(HERE / "mapview.py"), str(gj),
                              "-o", str(root / OUT / "map.html")]))
    for name, cmd in steps:
        r = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE, stderr=sys.stderr, text=True)
        if r.returncode:
            status.update(status="error", step=name, rc=r.returncode)
            print(json.dumps(status))
            return 1
        status[name] = (json.loads(r.stdout.strip().splitlines()[-1]).get("status", "ok")
                        if name == "sidecar" and r.stdout.strip() else "ok")
        if name == "sidecar" and status[name] == "ok":
            ensure_gitignore(root, ".jarvis/code-graph.json")
    with open(gj, encoding="utf-8") as f:
        g = json.load(f)
    status.update(status="ok", nodes=len(g.get("nodes", [])),
                  built_at_commit=(g.get("built_at_commit") or "")[:8] or None)
    print(json.dumps(status))
    return 0


def main():
    p = argparse.ArgumentParser(prog="codemap")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("path", nargs="?", default=".")
    b.add_argument("--label", choices=["ollama"], help="name communities with a local model")
    s = sub.add_parser("status"); s.add_argument("path", nargs="?", default=".")
    q = sub.add_parser("ask"); q.add_argument("question"); q.add_argument("--budget", type=int, default=1500)
    q.add_argument("--path", default=".")
    v = sub.add_parser("view"); v.add_argument("path", nargs="?", default="."); v.add_argument("--depth", type=int, default=0)
    i = sub.add_parser("install"); i.add_argument("path", nargs="?", default=".")
    r = sub.add_parser("refresh"); r.add_argument("path", nargs="?", default=".")
    r.add_argument("--no-sidecar", action="store_true", help="skip .jarvis/code-graph.json")
    r.add_argument("--no-view", action="store_true", help="skip graphify-out/map.html")
    a = p.parse_args()
    sys.exit({"build": cmd_build, "status": cmd_status, "ask": cmd_ask, "view": cmd_view,
              "install": cmd_install, "refresh": cmd_refresh}[a.cmd](a) or 0)


if __name__ == "__main__":
    main()
