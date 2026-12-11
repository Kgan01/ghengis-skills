"""Tests for skills/seed-scout/scripts/seed_data.py (offline: the NSF API is faked)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "seed-scout" / "scripts"
sys.path.insert(0, str(_SCRIPTS))

import seed_data  # noqa: E402


def _nsf_page(awards):
    return json.dumps({"response": {"award": awards}}).encode()


def test_nsf_keeps_only_small_business_awards_and_pages():
    page1 = [{"id": str(i), "title": f"Weed robot {i}", "awardeeName": "Acme Robotics, Inc.",
              "fundProgramName": "SBIR Phase I", "startDate": "06/01/2021",
              "fundsObligatedAmt": "275000", "abstractText": "laser weeding robot"} for i in range(25)]
    page1[3]["fundProgramName"] = "ECOLOGY"  # not a small-business award
    page2 = [{"id": "99", "title": "Weed robot II", "awardeeName": "Acme Robotics LLC",
              "fundProgramName": "SBIR Phase II", "startDate": "01/15/2023", "fundsObligatedAmt": "1000000"}]
    urls = []

    def opener(url):
        urls.append(url)
        return _nsf_page(page1 if "offset=1&" in url else page2)

    recs = list(seed_data.nsf_fetch(["weed robot"], 2015, None, 100, opener=opener, pause=0))
    assert len(recs) == 25  # 24 SBIR from page 1 + 1 from page 2
    assert "offset=26" in urls[1]
    assert recs[-1]["phase"] == "II" and recs[0]["phase"] == "I"
    assert recs[0]["firm_key"] == recs[-1]["firm_key"] == "acme robotics"
    assert recs[0]["year"] == 2021 and recs[0]["amount"] == 275000.0


def test_sbir_csv_filters_year_and_agency(tmp_path):
    path = tmp_path / "awards.csv"
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Company", "Award Title", "Agency", "Phase", "Program", "Agency Tracking Number",
                    "Award Year", "Award Amount", "Research Keywords", "Abstract"])
        w.writerow(["Old Co", "Old award", "NSF", "Phase I", "SBIR", "A1", "2010", "100,000", "", "old"])
        w.writerow(["Records Co", "Public records search", "NSF", "Phase I", "SBIR", "A2", "2020", "$275,000",
                    "records", "searchable public records"])
        w.writerow(["Navy Co", "Sonar", "DOD", "Phase II", "SBIR", "A3", "2021", "1,000,000", "", "sonar"])
    recs = list(seed_data.sbir_records(str(path), since=2015, agencies=["nsf"]))
    assert [r["award_id"] for r in recs] == ["A2"]
    assert recs[0]["amount"] == 275000.0 and recs[0]["phase"] == "I"
    assert recs[0]["abstract"].startswith("records ")


def test_rank_groups_by_company_and_orders_by_match():
    recs = [
        {"firm": "Laser Weed Inc", "firm_key": "laser weed", "title": "Laser weeding robot",
         "abstract": "computer vision tells weed from crop, laser kills weed without herbicide",
         "agency": "NSF", "phase": "I", "year": 2019, "amount": 225000, "source": "nsf", "award_id": "1"},
        {"firm": "Laser Weed Inc", "firm_key": "laser weed", "title": "Laser weeding at scale",
         "abstract": "weed detection robot fleet", "agency": "USDA", "phase": "II", "year": 2022,
         "amount": 600000, "source": "sbir.gov", "award_id": "2"},
        {"firm": "Sonar Co", "firm_key": "sonar", "title": "Underwater sonar", "abstract": "acoustic imaging",
         "agency": "DOD", "phase": "I", "year": 2020, "amount": 150000, "source": "sbir.gov", "award_id": "3"},
        {"firm": "Spray Co", "firm_key": "spray", "title": "Precision herbicide spraying robot",
         "abstract": "robot sprays weed only", "agency": "USDA", "phase": "I", "year": 2018,
         "amount": 100000, "source": "sbir.gov", "award_id": "4"},
    ]
    out = seed_data.rank(recs, "a farm robot that kills weeds without chemicals using a laser", top=5)
    firms = [c["firm"] for c in out]
    assert firms[0] == "Laser Weed Inc"
    assert "Sonar Co" not in firms
    top = out[0]
    assert top["award_count"] == 2 and top["reached_phase_ii"] is True
    assert top["total_amount"] == 825000 and top["first_year"] == 2019 and top["last_year"] == 2022
    assert top["matched_terms"]


def test_cli_rank_round_trip(tmp_path, capsys):
    data = tmp_path / "a.jsonl"
    data.write_text(json.dumps({"firm": "Records Co", "title": "Public records request tracker",
                                "abstract": "deadline tracking for public records requests",
                                "source": "nsf", "award_id": "9"}) + "\n")
    out = tmp_path / "top.json"
    assert seed_data.main(["rank", str(data), "--idea", "public records request tracking", "-o", str(out)]) == 0
    result = json.loads(out.read_text())
    assert result[0]["firm"] == "Records Co"
