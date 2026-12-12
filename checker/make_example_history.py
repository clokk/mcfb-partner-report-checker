"""Write INVENTED reporting history (Jun-Oct 2026) for the partner history demo.

The builder pack has November only. This file exists to show what the page
would do with real history from Airtable. Every row is made up, the page
labels it as an example, and no check or total reads it.

    uv run python make_example_history.py
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
PACK = HERE.parent / "builder-pack" / "data"
OUT = HERE / "example" / "partner_history_EXAMPLE.csv"
MONTHS = [date(2026, m, 1) for m in (6, 7, 8, 9, 10)]


def next_month(d):
    return (d.replace(day=28) + timedelta(days=4)).replace(day=1)


def main():
    with open(PACK / "p4a_expected_reports_nov.csv", newline="") as f:
        partners = [r["partner_id"] for r in csv.DictReader(f)]
    rows = []
    for pid in partners:
        rng = random.Random(f"example-history-{pid}")  # same output every run
        habit = rng.choices(["prompt", "sometimes late", "often late"], weights=[60, 28, 12])[0]
        p_late = {"prompt": 0.08, "sometimes late": 0.35, "often late": 0.75}[habit]
        for m in MONTHS:
            due = next_month(m).replace(day=3)
            r = rng.random()
            if habit == "often late" and r < 0.12:
                rows.append([pid, m.strftime("%Y-%m"), "", "missing"])
                continue
            late = r < p_late
            day = due + timedelta(days=rng.randint(1, 6)) if late else due - timedelta(days=rng.randint(0, 4))
            rows.append([pid, m.strftime("%Y-%m"), day.isoformat(), "late" if late else "on time"])
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["partner_id", "reporting_month", "submitted_on", "status"])
        w.writerows(rows)
    print(f"{len(rows)} invented rows -> {OUT}")


if __name__ == "__main__":
    main()
