#!/usr/bin/env python3
"""sql_erd: build an entity-relationship diagram straight from SQL files.

Reads CREATE TABLE, ALTER TABLE ... ADD COLUMN / ADD CONSTRAINT ... FOREIGN KEY,
and DROP TABLE from .sql files (a schema file, a migrations folder, or both, in
name order). Writes a self-contained HTML page with a Mermaid erDiagram and a
table summary, or the raw Mermaid text with --mermaid.

Usage:
  sql_erd.py schema.sql migrations/ -o erd.html
  sql_erd.py db/ --around orders --hops 1 -o orders.html
  sql_erd.py db/ --mermaid > erd.mmd
"""
import argparse
import html
import json
import os
import re
import sys
from collections import OrderedDict

MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"
KIT = os.path.join(os.path.dirname(__file__), "..", "..", "visual-explain", "assets", "page.css")
IDENT = r'(?:"[^"]+"|[A-Za-z_][\w$]*)'
QNAME = rf'{IDENT}(?:\s*\.\s*{IDENT})?'
CONSTRAINT_WORDS = {"primary", "foreign", "unique", "check", "constraint", "exclude", "like"}


def strip_comments(sql):
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    out = []
    for line in sql.splitlines():
        # drop -- comments that are not inside a quoted string
        q = False
        for i, ch in enumerate(line):
            if ch == "'":
                q = not q
            elif ch == "-" and not q and line[i:i + 2] == "--":
                line = line[:i]
                break
        out.append(line)
    return "\n".join(out)


def unq(name):
    parts = [p.strip().strip('"') for p in name.split(".")]
    if len(parts) == 2 and parts[0].lower() == "public":  # default schema adds nothing
        parts = parts[1:]
    return ".".join(parts)


def split_top(body):
    parts, depth, cur, q = [], 0, [], False
    for ch in body:
        if ch == "'":
            q = not q
        if not q:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append("".join(cur).strip())
                cur = []
                continue
        cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


def body_after(sql, start):
    """Return the text inside the parenthesis that opens at or after start."""
    i = sql.index("(", start)
    depth, q = 0, False
    for j in range(i, len(sql)):
        ch = sql[j]
        if ch == "'":
            q = not q
        if q:
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return sql[i + 1:j], j
    return sql[i + 1:], len(sql)


def cols(text):
    return [unq(c) for c in re.findall(IDENT, text)]


class Schema:
    def __init__(self):
        self.tables = OrderedDict()  # name -> {"cols": OrderedDict(col -> info), "src": file}
        self.fks = []  # (child, [cols], parent, [pcols], nullable)

    def table(self, name, src=None):
        t = self.tables.setdefault(name, {"cols": OrderedDict(), "src": src, "stub": src is None})
        if src and t["stub"]:
            t["src"], t["stub"] = src, False
        return t

    def column(self, tname, item):
        m = re.match(rf"\s*({IDENT})\s+(.*)$", item, re.S)
        if not m:
            return
        name, rest = unq(m.group(1)), m.group(2)
        typ = re.match(r"[A-Za-z_][\w ]*?(?:\([^)]*\))?(?:\[\])?(?=\s|$)", rest.strip())
        typ = typ.group(0).strip() if typ else rest.split()[0]
        low = rest.lower()
        info = {"type": typ, "pk": "primary key" in low, "notnull": "not null" in low or "primary key" in low,
                "unique": " unique" in " " + low}
        self.table(tname)["cols"][name] = info
        r = re.search(rf"references\s+({QNAME})\s*(?:\(([^)]*)\))?", rest, re.I)
        if r:
            self.fks.append((tname, [name], unq(r.group(1)), cols(r.group(2) or "id"), not info["notnull"]))

    def constraint(self, tname, item):
        low = item.lower()
        pk = re.search(r"primary\s+key\s*\(([^)]*)\)", item, re.I)
        if pk:
            for c in cols(pk.group(1)):
                if c in self.table(tname)["cols"]:
                    self.table(tname)["cols"][c]["pk"] = True
        fk = re.search(rf"foreign\s+key\s*\(([^)]*)\)\s*references\s+({QNAME})\s*(?:\(([^)]*)\))?", item, re.I)
        if fk:
            cc = cols(fk.group(1))
            nullable = any(not self.table(tname)["cols"].get(c, {}).get("notnull") for c in cc)
            self.fks.append((tname, cc, unq(fk.group(2)), cols(fk.group(3) or "id"), nullable))
        return "primary" in low or "foreign" in low

    def feed(self, sql, src):
        sql = strip_comments(sql)
        for m in re.finditer(rf"create\s+(?:(?:global|local)\s+)?(?:temp(?:orary)?\s+|unlogged\s+)?table\s+(?:if\s+not\s+exists\s+)?({QNAME})\s*\(", sql, re.I):
            name = unq(m.group(1))
            body, _ = body_after(sql, m.end() - 1)
            self.table(name, src)
            for item in split_top(body):
                first = item.split(None, 1)[0].lower().strip('"') if item.strip() else ""
                if first in CONSTRAINT_WORDS:
                    self.constraint(name, item)
                else:
                    self.column(name, item)
        for m in re.finditer(rf"alter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?({QNAME})\s+(.*?);", sql, re.I | re.S):
            name, rest = unq(m.group(1)), m.group(2)
            if name not in self.tables:
                continue
            for act in split_top(rest):
                a = re.match(r"\s*add\s+(?:column\s+)?(?:if\s+not\s+exists\s+)?(.*)$", act, re.I | re.S)
                if not a:
                    d = re.match(rf"\s*drop\s+column\s+(?:if\s+exists\s+)?({IDENT})", act, re.I)
                    if d:
                        self.tables[name]["cols"].pop(unq(d.group(1)), None)
                    continue
                item = a.group(1)
                first = item.split(None, 1)[0].lower() if item.strip() else ""
                if first in CONSTRAINT_WORDS:
                    self.constraint(name, item)
                else:
                    self.column(name, item)
        for m in re.finditer(rf"drop\s+table\s+(?:if\s+exists\s+)?({QNAME}(?:\s*,\s*{QNAME})*)", sql, re.I):
            for n in m.group(1).split(","):
                self.tables.pop(unq(n), None)
        # a referenced table we never saw (e.g. auth.users) becomes a stub
        for _, _, parent, _, _ in self.fks:
            self.table(parent)


def files_from(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, fs in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d not in {"node_modules", ".git", "seeds", "seed", "fixtures"})
                out += [os.path.join(root, f) for f in sorted(fs) if f.endswith(".sql")]
        else:
            out.append(p)
    return out


def ent(name):
    return re.sub(r"\W", "_", name)


def mtype(t):
    t = re.sub(r"\(.*?\)", "", t).replace("[]", "_array").strip()
    return re.sub(r"\W+", "_", t) or "unknown"


def select(schema, around, hops):
    if not around:
        return set(schema.tables)
    keep = {a for a in around if a in schema.tables}
    missing = [a for a in around if a not in schema.tables]
    if missing:
        sys.exit("unknown table(s): " + ", ".join(missing))
    for _ in range(hops):
        nxt = set(keep)
        for c, _, p, _, _ in schema.fks:
            if c in keep or p in keep:
                nxt |= {c, p}
        keep = nxt
    return keep


def mermaid(schema, keep, max_cols):
    lines = ["erDiagram"]
    for name in schema.tables:
        if name not in keep:
            continue
        t = schema.tables[name]
        fkcols = {c for ch, cc, _, _, _ in schema.fks if ch == name for c in cc}
        lines.append(f"  {ent(name)} {{")
        items = list(t["cols"].items())
        shown = [x for x in items if x[1]["pk"] or x[0] in fkcols]
        shown += [x for x in items if x not in shown][: max(0, max_cols - len(shown))]
        for c, info in shown:
            keys = ",".join(k for k, on in (("PK", info["pk"]), ("FK", c in fkcols), ("UK", info["unique"] and not info["pk"])) if on)
            lines.append(f"    {mtype(info['type'])} {ent(c)}{(' ' + keys) if keys else ''}")
        if len(items) > len(shown):
            lines.append(f'    more {ent("_" + str(len(items) - len(shown)) + "_columns")}')
        if t["stub"]:
            lines.append("    external defined_elsewhere")
        lines.append("  }")
    seen = set()
    for child, cc, parent, _, nullable in schema.fks:
        if child not in keep or parent not in keep:
            continue
        key = (child, parent, tuple(cc))
        if key in seen:
            continue
        seen.add(key)
        left = "|o" if nullable else "||"
        lines.append(f'  {ent(parent)} {left}--o{{ {ent(child)} : "{",".join(cc)}"')
    return "\n".join(lines)


def page(schema, keep, mm, title):
    kit = open(KIT, encoding="utf-8").read() if os.path.exists(KIT) else "body{font:16px system-ui;margin:24px}"
    real = [n for n in schema.tables if n in keep and not schema.tables[n]["stub"]]
    fk_in = {n: 0 for n in schema.tables}
    fk_out = {n: 0 for n in schema.tables}
    for c, _, p, _, _ in schema.fks:
        fk_out[c] += 1
        fk_in[p] += 1
    hub = max(real, key=lambda n: fk_in[n], default=None)
    rels = sum(1 for c, _, p, _, _ in schema.fks if c in keep and p in keep)
    answer = f"{len(real)} tables, {rels} foreign keys" + (f"; the busiest table is <code>{html.escape(hub)}</code> ({fk_in[hub]} keys point to it)." if hub and fk_in[hub] else ".")
    ext = max((n for n in keep if schema.tables[n]["stub"]), key=lambda n: fk_in[n], default=None)
    if ext and fk_in[ext] > (fk_in[hub] if hub else 0):
        answer += f" {fk_in[ext]} keys point to <code>{html.escape(ext)}</code>, which is defined outside these files."
    stubs = [n for n in keep if schema.tables[n]["stub"]]
    rows = "".join(
        f"<tr><td class='mono'>{html.escape(n)}</td><td class='num'>{len(schema.tables[n]['cols'])}</td>"
        f"<td class='num'>{fk_out[n]}</td><td class='num'>{fk_in[n]}</td><td class='muted mono'>{html.escape(os.path.basename(schema.tables[n]['src'] or ''))}</td></tr>"
        for n in sorted(real, key=lambda n: (-fk_in[n], n)))
    stub_note = (f"<p class='muted'>Referenced but defined elsewhere: {', '.join('<code>' + html.escape(s) + '</code>' for s in sorted(stubs))}.</p>" if stubs else "")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><style>{kit}
#erd svg{{max-width:none}} #erd{{overflow:auto}}</style></head><body>
<h1>{html.escape(title)}</h1>
<p class="answer">{answer}</p>
<figure><div id="erd"><pre class="mermaid">{html.escape(mm)}</pre></div>
<figcaption>Every box is a table from the SQL; every line is a foreign key, labelled with its column. A circle at the parent end means the key may be null.</figcaption></figure>
{stub_note}
<h2>Tables by how much depends on them</h2>
<div class="table-wrap"><table class="data"><thead><tr><th>Table</th><th class="num">Columns</th><th class="num">Keys out</th><th class="num">Keys in</th><th>Defined in</th></tr></thead><tbody>{rows}</tbody></table></div>
<script src="{MERMAID}"></script>
<script>mermaid.initialize({{startOnLoad:true,securityLevel:'strict',theme:matchMedia('(prefers-color-scheme: dark)').matches?'dark':'neutral',er:{{useMaxWidth:false}}}});</script>
</body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="+", help=".sql files or folders (read in name order)")
    ap.add_argument("-o", "--out", help="HTML output path")
    ap.add_argument("--mermaid", action="store_true", help="print Mermaid text instead of a page")
    ap.add_argument("--json", action="store_true", help="print the parsed schema as JSON")
    ap.add_argument("--around", help="comma-separated tables to centre on")
    ap.add_argument("--hops", type=int, default=1)
    ap.add_argument("--max-cols", type=int, default=8, help="columns shown per table (keys always shown)")
    ap.add_argument("--title", default="Database schema")
    a = ap.parse_args()
    s = Schema()
    fs = files_from(a.paths)
    if not fs:
        sys.exit("no .sql files found")
    for f in fs:
        s.feed(open(f, encoding="utf-8", errors="replace").read(), f)
    keep = select(s, [x.strip() for x in a.around.split(",")] if a.around else None, a.hops)
    if a.json:
        print(json.dumps({"tables": s.tables, "fks": s.fks}, indent=2, default=list))
        return
    mm = mermaid(s, keep, a.max_cols)
    if a.mermaid or not a.out:
        print(mm)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(page(s, keep, mm, a.title))
        real = sum(1 for n in keep if not s.tables[n]["stub"])
        print(f"wrote {a.out}: {real} tables, {len([1 for c,_,p,_,_ in s.fks if c in keep and p in keep])} foreign keys from {len(fs)} file(s)", file=sys.stderr)


if __name__ == "__main__":
    main()
