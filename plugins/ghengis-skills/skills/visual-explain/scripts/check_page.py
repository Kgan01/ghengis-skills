#!/usr/bin/env python3
"""check_page: lint a visual-explain page before handing it over.

FAIL = must fix. WARN = look at it. Exit code 1 if any FAIL.
Usage: check_page.py page.html [more.html ...]
"""
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlparse

ALLOWED_HOSTS = {"cdn.jsdelivr.net", "cdnjs.cloudflare.com", "unpkg.com"}
MAX_KB = 2048
SECRET = re.compile(r"(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|xox[bp]-[A-Za-z0-9-]{20,})")


class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.remote = []
        self.title = ""
        self._in_title = False
        self.viewport = False
        self.figures = 0
        self.captions = 0
        self.text = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append(tag)
        if tag == "title":
            self._in_title = True
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "meta" and a.get("name") == "viewport":
            self.viewport = True
        if tag == "figure":
            self.figures += 1
        if tag == "figcaption":
            self.captions += 1
        for k in ("src", "href"):
            v = a.get(k)
            if not v:
                continue
            if tag == "a" and k == "href":
                continue  # ordinary links are fine
            u = urlparse(v)
            if u.scheme in ("http", "https") or v.startswith("//"):
                self.remote.append((tag, v, u.hostname or ""))

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.text.append(data)


def check(path):
    raw = open(path, encoding="utf-8", errors="replace").read()
    s = Scan()
    s.feed(raw)
    out = []
    fail = lambda m: out.append(("FAIL", m))
    warn = lambda m: out.append(("WARN", m))
    if not raw.lstrip()[:15].lower().startswith("<!doctype html"):
        fail("missing <!DOCTYPE html> at the top")
    if not s.title.strip():
        fail("missing or empty <title>")
    if not s.viewport:
        fail("missing <meta name=\"viewport\">: page will be tiny on phones")
    for tag, url, host in s.remote:
        if host not in ALLOWED_HOSTS:
            fail(f"<{tag}> loads from {host or url}: only {', '.join(sorted(ALLOWED_HOSTS))} allowed")
        elif tag == "link":
            warn(f"stylesheet from {host}: prefer inlining CSS")
    if "prefers-color-scheme" not in raw:
        warn("no dark mode: inline assets/page.css or add a prefers-color-scheme block")
    kb = len(raw.encode("utf-8")) // 1024
    if kb > MAX_KB:
        fail(f"{kb} KB: too large to share; trim embedded data")
    elif kb > 500:
        warn(f"{kb} KB: heavy for a phone")
    if SECRET.search(raw):
        fail("looks like a secret (API key, token or private key) is on the page")
    if s.figures and s.captions < s.figures:
        warn(f"{s.figures - s.captions} figure(s) without a <figcaption> stating the claim")
    words = len(" ".join(s.text).split())
    if words > 2500:
        warn(f"{words} words of prose: pages should be figures with captions, not essays")
    if "class=\"answer\"" not in raw and "class='answer'" not in raw:
        warn("no .answer line: the first screen should state the answer")
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bad = False
    for p in sys.argv[1:]:
        res = check(p)
        if not res:
            print(f"{p}: OK")
        for level, msg in res:
            print(f"{p}: {level} {msg}")
            bad |= level == "FAIL"
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
