"""Read this month's partner reports out of Airtable, read-only.

Writes one CSV per table into exports/, with the same columns as the
builder pack's files, so the checks read Airtable and the pack the same way.
A field Airtable leaves empty stays empty: a blank is not a zero.
"""

import csv
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
PACK = HERE.parent / "builder-pack" / "data"
EXPORTS = HERE / "exports"

# Airtable table -> the pack file whose columns it mirrors.
TABLES = {
    "Partner reports": "p4a_partner_reports_nov.csv",
    "Reports by ZIP": "p4a_partner_reports_nov_by_zip.csv",
    "Expected reports": "p4a_expected_reports_nov.csv",
}


def load_env():
    env = {}
    path = HERE.parent / ".env.local"
    for line in path.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    env.update({k: v for k, v in os.environ.items() if k.startswith("AIRTABLE_")})
    return env


def fetch_table(token, base, table):
    records, offset = [], None
    while True:
        q = {"pageSize": "100"}
        if offset:
            q["offset"] = offset
        url = f"https://api.airtable.com/v0/{base}/{urllib.parse.quote(table)}?{urllib.parse.urlencode(q)}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            page = json.load(resp)
        records += page["records"]
        offset = page.get("offset")
        if not offset:
            return records


def cell(value):
    if value is None:
        return ""
    if value is True:
        return "yes"
    if value is False:
        return "no"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def fetch_all():
    """Pull every table and write exports/. Raises on any problem, writing nothing."""
    env = load_env()
    token, base = env.get("AIRTABLE_TOKEN"), env.get("AIRTABLE_BASE_ID")
    if not token or not base:
        raise RuntimeError("AIRTABLE_TOKEN and AIRTABLE_BASE_ID must be set in .env.local")
    pulled = {}
    for table, pack_file in TABLES.items():
        with open(PACK / pack_file, newline="") as f:
            columns = next(csv.reader(f))
        records = fetch_table(token, base, table)
        missing = [c for c in columns if not any(c in r["fields"] for r in records)]
        # Checkbox fields are left out of the API reply when unticked.
        missing = [c for c in missing if c != "on_link2feed"]
        if missing:
            raise RuntimeError(f"{table}: Airtable has no field named {missing}. Refusing the export.")
        rows = [[cell(r["fields"].get(c, False if c == "on_link2feed" else None)) for c in columns] for r in records]
        rows.sort()
        pulled[pack_file] = (table, columns, rows)
    # Write only once every table has come back, so exports/ is never half old, half new.
    EXPORTS.mkdir(exist_ok=True)
    for pack_file, (table, columns, rows) in pulled.items():
        tmp = EXPORTS / (pack_file + ".tmp")
        with open(tmp, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(columns)
            w.writerows(rows)
        tmp.replace(EXPORTS / pack_file)
    return {table: len(rows) for table, _, rows in pulled.values()}


def main():
    try:
        counts = fetch_all()
    except RuntimeError as e:
        sys.exit(str(e))
    for table, n in counts.items():
        print(f"{table}: {n} records")


if __name__ == "__main__":
    main()
