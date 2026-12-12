"""Run the November partner report checks and write one HTML page.

    uv run python run.py              # reads exports/ (written by fetch.py from Airtable)
    uv run python run.py --pack       # reads the builder pack's CSV files directly

Same input, same output: the page carries a fingerprint of the input files and
of checks.sql, so two runs can be shown to have used the same data and rules.
"""

import hashlib
import sys
from datetime import date
from pathlib import Path

import duckdb

from page import render

HERE = Path(__file__).parent
PACK = HERE.parent / "builder-pack" / "data"
OUT = HERE / "out"

MONTH = date(2026, 11, 1)
DUE = date(2026, 12, 3)
# Days with no distributions scheduled. The pack's calendar only covers Dec 11-31.
CLOSED_DAYS = [(date(2026, 11, 26), "Thanksgiving Day")]

CHECK_LABELS = {
    "extra_zeros": "Extra zeros",
    "swapped": "Households and people swapped",
    "ages_dont_add_up": "Age bands don't add up",
    "ethnicity_doesnt_add_up": "Ethnicity doesn't add up",
    "zip_total_doesnt_match": "ZIP total doesn't match",
    "blank_not_zero": "Blank, not zero",
    "duplicate": "Sent twice",
    "zip_outside_area": "ZIP outside service area",
    "date_matches_no_distribution": "Date matches no distribution",
}


def inputs(use_pack):
    src = PACK if use_pack else HERE / "exports"
    files = {
        "reports": src / "p4a_partner_reports_nov.csv",
        "by_zip": src / "p4a_partner_reports_nov_by_zip.csv",
        "expected": src / "p4a_expected_reports_nov.csv",
        # Link2Feed's de-identified visits: no names, a random key per person.
        "visits": PACK / "p4a_visits_deidentified.csv",
        # Reference lists, not kept in Airtable.
        "partners": PACK / "shared_partners.csv",
        "zips": PACK / "shared_zip_codes.csv",
    }
    for name, path in files.items():
        if not path.exists():
            hint = " Run fetch.py first, or use --pack." if not use_pack else ""
            sys.exit(f"Missing {path}.{hint}")
    return files


def fingerprint(paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:12]


def load(con, files):
    types = {
        "reports": "{'date_of_distribution': 'DATE', 'submitted_on': 'DATE'}",
        "by_zip": "{'zip': 'VARCHAR', 'people': 'BIGINT'}",
        "zips": "{'zip': 'VARCHAR'}",
        "visits": "{'home_zip': 'VARCHAR', 'person_key': 'VARCHAR', 'visit_date': 'DATE'}",
    }
    for name, path in files.items():
        t = f", types={types[name]}" if name in types else ""
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_csv('{path}', header=true{t})")
    con.execute("CREATE TABLE params AS SELECT ?::DATE AS month_start, ?::DATE AS due_date", [MONTH, DUE])
    con.execute("CREATE TABLE closed_days (day DATE, name VARCHAR)")
    con.executemany("INSERT INTO closed_days VALUES (?, ?)", CLOSED_DAYS)
    con.execute((HERE / "checks.sql").read_text())


DECISIONS_LOG = HERE / "decisions.jsonl"


def read_decisions():
    import json
    if not DECISIONS_LOG.exists():
        return []
    return [json.loads(line) for line in DECISIONS_LOG.read_text().splitlines() if line.strip()]


def build_page(use_pack=False, label=None, banner=""):
    files = inputs(use_pack)
    con = duckdb.connect()
    load(con, files)
    stamp = {"input": fingerprint(files.values()), "rules": fingerprint([HERE / "checks.sql", Path(__file__), HERE / "page.py"])}
    label = label or ("builder pack CSV files" if use_pack else "Airtable export (read-only)")
    page = render(con, label, stamp, read_decisions())
    if banner:
        a, b = page.index("<!--STATUS-->"), page.index("<!--/STATUS-->")
        page = page[:a] + banner + page[b:]
    return con, stamp, page


def main():
    con, stamp, page = build_page("--pack" in sys.argv)
    OUT.mkdir(exist_ok=True)
    out = OUT / "report-2026-11.html"
    out.write_text(page)
    n = con.execute("SELECT count(*) FROM report_flags").fetchone()[0]
    m = con.execute("SELECT count(*) FROM chase_list").fetchone()[0]
    print(f"{n} flags, {m} partners to chase -> {out}")
    print(f"run stamp: input {stamp['input']} · rules {stamp['rules']}")


if __name__ == "__main__":
    main()
