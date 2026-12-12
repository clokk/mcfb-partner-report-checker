"""Compare the checker's flags with the pack's answer key.

    uv run python test_answer_key.py [--pack]

Prints what was caught, what was missed, and any flag the key doesn't list
(a false flag costs staff time). Exits 1 if anything was missed or extra.
"""

import csv
import sys

import duckdb

import run

KEY = run.PACK / "p4a_ANSWER_KEY_seeded_issues.csv"

# Answer-key issue -> the check that should raise it.
ISSUE_TO_CHECK = {
    "No report by the 8th": "missing",
    "Extra zeros": "extra_zeros",
    "Households and individuals swapped": "swapped",
    "ZIP total doesn't match individuals": "zip_total_doesnt_match",
    "Age bands don't add up": "ages_dont_add_up",
    "Duplicate submission": "duplicate",
    "ZIP outside MCFB's service area": "zip_outside_area",
    "Blank instead of 0": "blank_not_zero",
    "Date matches no distribution": "date_matches_no_distribution",
}


def main():
    con = duckdb.connect()
    run.load(con, run.inputs("--pack" in sys.argv))
    got = {(r or p, c) for r, p, c in con.execute(
        "SELECT report_id, partner_id, check_id FROM report_flags").fetchall()}
    got |= {(p, "missing") for (p,) in con.execute("SELECT partner_id FROM chase_list").fetchall()}

    with open(KEY, newline="") as f:
        want = {(row["report_id"] or row["partner_id"], ISSUE_TO_CHECK[row["issue"]]) for row in csv.DictReader(f)}

    caught, missed, extra = want & got, want - got, got - want
    print(f"caught {len(caught)} of {len(want)}")
    for m in sorted(missed):
        print("  MISSED", m)
    for e in sorted(extra):
        print("  EXTRA ", e)
    sys.exit(1 if missed or extra else 0)


if __name__ == "__main__":
    main()
