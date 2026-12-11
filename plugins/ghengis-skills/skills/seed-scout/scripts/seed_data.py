#!/usr/bin/env python3
"""seed_data: gather funded SBIR/STTR awards and rank the companies closest to an idea.

Three steps, each one a subcommand. Every step writes plain JSON lines so the
next step (or a person, or a database) can read it. Standard library only.

  nsf    Pull SBIR/STTR awards from the NSF Award Search API.
  sbir   Normalize an award file downloaded from SBIR.gov (CSV) into the same shape.
  rank   Score every award against the idea, group by company, keep the top N.

Usage:
  seed_data.py nsf --keyword "weed robot" --keyword "precision agriculture" --since 2015 -o nsf.jsonl
  seed_data.py sbir award_data.csv --since 2015 -o sbir.jsonl
  seed_data.py rank nsf.jsonl sbir.jsonl --idea "a farm robot that kills weeds without chemicals" --top 30 -o top.json

Every record keeps where it came from (source, award id or tracking number), so
every claim built on it can be cited back to a public award record.
"""
import argparse
import csv
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

NSF_URL = "https://api.nsf.gov/services/v1/awards.json"
NSF_FIELDS = ("id,title,awardeeName,ueiNumber,startDate,date,fundsObligatedAmt,"
              "estimatedTotalAmt,fundProgramName,awardeeStateCode,abstractText")
NSF_PAGE = 25  # the API's maximum results per page
SBIR_PROGRAMS = ("SBIR", "STTR", "SMALL BUSINESS")

# SBIR.gov download columns, per its award data dictionary. Several spellings
# seen across exports are accepted for each field.
SBIR_COLUMNS = {
    "firm": ("Company", "firm"),
    "title": ("Award Title", "award_title"),
    "agency": ("Agency", "agency"),
    "branch": ("Branch", "branch"),
    "phase": ("Phase", "phase"),
    "program": ("Program", "program"),
    "tracking": ("Agency Tracking Number", "agency_tracking_number"),
    "contract": ("Contract", "contract"),
    "year": ("Award Year", "award_year"),
    "amount": ("Award Amount", "award_amount"),
    "uei": ("UEI", "uei"),
    "url": ("Company Website", "company_url"),
    "state": ("State", "state"),
    "keywords": ("Research Keywords", "research_area_keywords"),
    "abstract": ("Abstract", "abstract"),
}

STOP = set("""a about above after again against all also an and any are as at be because been
before being below between both but by can could did do does doing down during each few for
from further had has have having he her here hers him his how i if in into is it its itself
just me more most my no nor not now of off on once only or other our ours out over own same
she should so some such than that the their theirs them then there these they this those
through to too under until up very was we were what when where which while who whom why will
with would you your yours phase project sbir sttr small business innovation research proposed
will provide develop development technology company product commercial market this the
broader impact intellectual merit potential nsf award statutory mission reflects deemed worthy
support evaluation using foundation review criteria""".split())


def log(msg):
    print(msg, file=sys.stderr)


def norm_firm(name):
    """Company key: lower case, punctuation and legal suffixes removed."""
    s = re.sub(r"[^a-z0-9 ]", " ", (name or "").lower())
    s = re.sub(r"\b(inc|llc|l l c|corp|corporation|co|company|ltd|incorporated|pbc|lp)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def to_number(value):
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace("$", "").replace(",", ""))
    except ValueError:
        return None


def year_of(value):
    m = re.search(r"(19|20)\d\d", str(value or ""))
    return int(m.group(0)) if m else None


# ---------------------------------------------------------------- nsf

def nsf_record(a):
    program = a.get("fundProgramName") or ""
    if isinstance(program, list):
        program = "; ".join(program)
    phase = "II" if re.search(r"phase\s*ii\b", program, re.I) else ("I" if re.search(r"phase\s*i\b", program, re.I) else "")
    return {
        "source": "nsf",
        "award_id": str(a.get("id", "")),
        "firm": a.get("awardeeName", ""),
        "firm_key": norm_firm(a.get("awardeeName", "")),
        "uei": a.get("ueiNumber", ""),
        "agency": "NSF",
        "program": program,
        "phase": phase,
        "year": year_of(a.get("startDate") or a.get("date")),
        "amount": to_number(a.get("fundsObligatedAmt") or a.get("estimatedTotalAmt")),
        "state": a.get("awardeeStateCode", ""),
        "title": a.get("title", ""),
        "abstract": a.get("abstractText", ""),
        "url": f"https://www.nsf.gov/awardsearch/showAward?AWD_ID={a.get('id', '')}",
    }


def is_small_business(program):
    return any(p in (program or "").upper() for p in SBIR_PROGRAMS)


def nsf_fetch(keywords, since, until, max_per_keyword, opener=None, pause=0.5):
    """Yield normalized SBIR/STTR records for each keyword. opener is injectable for tests."""
    opener = opener or (lambda url: urllib.request.urlopen(url, timeout=60).read())
    seen = set()
    for kw in keywords:
        offset, got = 1, 0
        while got < max_per_keyword:
            params = {
                "keyword": kw,
                "printFields": NSF_FIELDS,
                "rpp": NSF_PAGE,
                "offset": offset,
                "startDateStart": f"01/01/{since}",
            }
            if until:
                params["startDateEnd"] = f"12/31/{until}"
            url = NSF_URL + "?" + urllib.parse.urlencode(params)
            data = json.loads(opener(url))
            awards = (data.get("response") or {}).get("award") or []
            if not awards:
                break
            for a in awards:
                rec = nsf_record(a)
                if not is_small_business(rec["program"]) or rec["award_id"] in seen:
                    continue
                seen.add(rec["award_id"])
                got += 1
                yield rec
            if len(awards) < NSF_PAGE:
                break
            offset += NSF_PAGE
            time.sleep(pause)


# ---------------------------------------------------------------- sbir.gov file

def pick(row, names):
    for n in names:
        if n in row and row[n] not in (None, ""):
            return row[n]
    return ""


def sbir_records(path, since=None, agencies=None):
    agencies = {a.upper() for a in agencies or []}
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        for row in csv.DictReader(fh):
            row = {k.strip(): v for k, v in row.items() if k}
            agency = pick(row, SBIR_COLUMNS["agency"])
            year = year_of(pick(row, SBIR_COLUMNS["year"]))
            if since and (year is None or year < since):
                continue
            if agencies and agency.upper() not in agencies:
                continue
            firm = pick(row, SBIR_COLUMNS["firm"])
            yield {
                "source": "sbir.gov",
                "award_id": pick(row, SBIR_COLUMNS["tracking"]) or pick(row, SBIR_COLUMNS["contract"]),
                "firm": firm,
                "firm_key": norm_firm(firm),
                "uei": pick(row, SBIR_COLUMNS["uei"]),
                "agency": agency,
                "program": pick(row, SBIR_COLUMNS["program"]),
                "phase": re.sub(r"(?i)phase\s*", "", pick(row, SBIR_COLUMNS["phase"])).strip(),
                "year": year,
                "amount": to_number(pick(row, SBIR_COLUMNS["amount"])),
                "state": pick(row, SBIR_COLUMNS["state"]),
                "title": pick(row, SBIR_COLUMNS["title"]),
                "abstract": " ".join(x for x in (pick(row, SBIR_COLUMNS["keywords"]),
                                                 pick(row, SBIR_COLUMNS["abstract"])) if x),
                "url": pick(row, SBIR_COLUMNS["url"]),
            }


# ---------------------------------------------------------------- rank

def tokens(text):
    words = re.findall(r"[a-z][a-z0-9\-]{2,}", (text or "").lower())
    return [w for w in words if w not in STOP]


def rank(records, idea, top=30, min_score=0.0):
    """Score each award against the idea (TF-IDF cosine on title + abstract),
    then group by company and return the top companies, best first."""
    records = [r for r in records if (r.get("title") or r.get("abstract"))]
    docs = [Counter(tokens((r.get("title", "") + " ") * 2 + r.get("abstract", ""))) for r in records]
    df = Counter()
    for d in docs:
        df.update(d.keys())
    n = len(docs) or 1

    def vec(counter):
        v = {t: (1 + math.log(c)) * (math.log((n + 1) / (df.get(t, 0) + 1)) + 1) for t, c in counter.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    q = vec(Counter(tokens(idea)))
    companies = defaultdict(lambda: {"awards": [], "score": 0.0, "shared": Counter()})
    for r, d in zip(records, docs):
        v = vec(d)
        score = sum(q[t] * v.get(t, 0.0) for t in q)
        if score <= min_score:
            continue
        key = r.get("firm_key") or norm_firm(r.get("firm"))
        c = companies[key]
        c["awards"].append(dict(r, score=round(score, 4)))
        c["score"] = max(c["score"], score)
        for t in q:
            if t in v:
                c["shared"][t] += 1

    out = []
    for key, c in companies.items():
        awards = sorted(c["awards"], key=lambda a: -a["score"])
        phases = sorted({a.get("phase") for a in awards if a.get("phase")})
        years = [a["year"] for a in awards if a.get("year")]
        out.append({
            "firm": awards[0]["firm"],
            "firm_key": key,
            "score": round(c["score"], 4),
            "matched_terms": [t for t, _ in c["shared"].most_common(6)],
            "agencies": sorted({a.get("agency") for a in awards if a.get("agency")}),
            "phases": phases,
            "reached_phase_ii": any(p.upper().startswith("II") for p in phases),
            "first_year": min(years) if years else None,
            "last_year": max(years) if years else None,
            "total_amount": round(sum(a.get("amount") or 0 for a in awards)),
            "award_count": len(awards),
            "awards": [{k: a.get(k) for k in ("source", "award_id", "agency", "phase", "year",
                                              "amount", "title", "url", "score")} for a in awards[:5]],
        })
    out.sort(key=lambda c: (-c["score"], -c["award_count"]))
    return out[:top]


# ---------------------------------------------------------------- cli

def read_jsonl(paths):
    for p in paths:
        with open(p, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    yield json.loads(line)


def write_jsonl(records, path):
    count = 0
    fh = open(path, "w", encoding="utf-8") if path != "-" else sys.stdout
    try:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            count += 1
    finally:
        if fh is not sys.stdout:
            fh.close()
    return count


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("nsf", help="pull SBIR/STTR awards from the NSF Award Search API")
    a.add_argument("--keyword", action="append", required=True, help="repeat for several searches")
    a.add_argument("--since", type=int, default=2015)
    a.add_argument("--until", type=int)
    a.add_argument("--max", type=int, default=500, help="most awards kept per keyword")
    a.add_argument("-o", "--out", default="-")

    b = sub.add_parser("sbir", help="normalize an SBIR.gov award download (CSV)")
    b.add_argument("csv")
    b.add_argument("--since", type=int, default=2015)
    b.add_argument("--agency", action="append", help="keep only these agencies (repeatable)")
    b.add_argument("-o", "--out", default="-")

    c = sub.add_parser("rank", help="rank companies against the idea")
    c.add_argument("jsonl", nargs="+")
    c.add_argument("--idea", required=True)
    c.add_argument("--top", type=int, default=30)
    c.add_argument("-o", "--out", default="-")

    args = ap.parse_args(argv)
    if args.cmd == "nsf":
        n = write_jsonl(nsf_fetch(args.keyword, args.since, args.until, args.max), args.out)
        log(f"nsf: {n} SBIR/STTR awards")
    elif args.cmd == "sbir":
        n = write_jsonl(sbir_records(args.csv, args.since, args.agency), args.out)
        log(f"sbir.gov: {n} awards")
    else:
        result = rank(read_jsonl(args.jsonl), args.idea, args.top)
        text = json.dumps(result, indent=2, ensure_ascii=False)
        if args.out == "-":
            print(text)
        else:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
        log(f"rank: {len(result)} companies")
    return 0


if __name__ == "__main__":
    sys.exit(main())
