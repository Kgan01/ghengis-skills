#!/usr/bin/env python3
"""codemap: thin, safe wrapper around graphify for the code-map skill.

Subcommands:
  build [--label ollama] [path]   build graph + communities (no hosted model by default)
  status [path]                   is graphify-out/graph.json current with git HEAD?
  ask "<question>" [--budget N]   graphify query with a hard token budget
  view [path] [--depth N]         write graphify-out/map.html via mapview.py
  install [path]                  graphify claude install + portable paths + trail hook
"""
import argparse
import json
import os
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


def ensure_gitignore(root):
    gi = root / ".gitignore"
    if not (root / ".git").exists():
        return
    text = gi.read_text(encoding="utf-8") if gi.exists() else ""
    if not any(l.strip().rstrip("/") == OUT for l in text.splitlines()):
        with open(gi, "a", encoding="utf-8") as f:
            f.write(("" if text.endswith("\n") or not text else "\n") + OUT + "/\n")


def portable(cmd):
    """Replace an absolute path to the graphify binary with the bare command."""
    parts = cmd.split(" ", 1)
    if parts and parts[0].endswith("/graphify"):
        return "graphify" + (" " + parts[1] if len(parts) > 1 else "")
    return cmd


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
    print("installed: graphify hooks (portable), trail hook, .gitignore entry")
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
    a = p.parse_args()
    sys.exit({"build": cmd_build, "status": cmd_status, "ask": cmd_ask,
              "view": cmd_view, "install": cmd_install}[a.cmd](a) or 0)


if __name__ == "__main__":
    main()
