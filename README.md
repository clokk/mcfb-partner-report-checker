# Partner report checker

**Team:** Extra Zeros
**Problem:** Sensitive records (Problem 4, track A: monthly partner reports)
**Built at:** Houston Claude Code Impact Lab, December 12, 2026
**Demo video (1:47):** https://drive.google.com/file/d/1C0PSkjmU1IuIBMLMyjBMsKQdqYpYovOx/view
**Live snapshot (sample data):** https://extra-zeros-checker.vercel.app · deck: https://extra-zeros-checker.vercel.app/deck/

## In one line

For the Montgomery County Food Bank's Programs team: one page that checks every partner's monthly report the same way, every time, and says what a person needs to look at and why.

## Who it's for

The **Programs Manager**, who keeps the checklist of which partners have reported, chases the rest by text, email and phone, and checks the numbers by eye before totals go to leadership by the 8th. Today the totals depend on who checked. With this, the monthly check goes from eyeballing about 90 reports to deciding 12 flags, and anyone who runs it gets the same answer.

## What it does

It reads the month's partner reports straight from Airtable with a read-only key and runs fixed rules over them. It shows:

- the reports that need a person, each with the two numbers that disagree, a plain-language reason, a next step and a drafted message to the partner (English or Spanish)
- who still owes a report, with a drafted reminder for each
- unique people by ZIP from Link2Feed's de-identified visits
- totals as received and ready to report

A person decides every flag, and the decision goes to a log. Nothing is ever written back to Airtable.

**No AI reads the data.** The checks are fixed rules that run on the food bank's own machine. Partner data goes from their Airtable to that machine and nowhere else: not to Claude, and not to any other model. Claude Code helped build the checker, but it plays no part when the checker runs.

## How to try it

You need [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 and DuckDB for you).

1. **Without Airtable, on the sample files:**
   ```
   cd checker
   uv run python run.py --pack
   ```
   Open `checker/out/report-2026-11.html` in a browser.
2. **Check it against the pack's answer key:**
   ```
   uv run python test_answer_key.py --pack
   ```
   It prints `caught 15 of 15` and lists any missed or extra flags.
3. **Live from Airtable:** see the next section, then run:
   ```
   cd checker
   uv run python serve.py
   ```
   Open http://127.0.0.1:8767/. The page pulls Airtable on load and reloads itself when the data changes. The slide deck is at http://127.0.0.1:8767/deck.

## Connect your own Airtable

The checker reads Airtable with a **personal access token** (Airtable's name for an API key). It only needs to read.

1. **Have the three tables in one base,** named `Partner reports`, `Reports by ZIP` and `Expected reports`, with the same column names as the `p4a_*` files in `builder-pack/data/`. To try it on the sample data, create a base and import those three CSV files.
2. **Create a token** at https://airtable.com/create/tokens:
   - Name: anything, for example `partner report checker (read-only)`.
   - Scopes: **only** `data.records:read` and `schema.bases:read`. Leave every write scope off.
   - Access: **only** the one base from step 1.
   - Copy the token when Airtable shows it. It's shown only once.
3. **Find the base ID:** open the base in Airtable. It's the part of the address that starts with `app` (for example `airtable.com/appXXXXXXXXXXXXXX/...`).
4. **Save both on the computer that runs the checker:** copy `.env.example` (at the top of the repo) to `.env.local`, and fill in:
   ```
   AIRTABLE_TOKEN=pat...
   AIRTABLE_BASE_ID=app...
   ```
   `.env.local` is listed in `.gitignore`, so it is never committed. Don't paste the token anywhere else.
5. **Check it:** `cd checker && uv run python fetch.py` prints the record count for each table. If a column is missing or renamed, it says which one and writes nothing.

To stop access, revoke the token on the same Airtable page. Nothing else needs to change.

## What's real and what's faked

**Works today:**

- Live, read-only reads from Airtable through its REST API. A write attempt with the token returns 403.
- Every check, flag and number, from fixed SQL in `checker/checks.sql`. It catches all 15 issues planted in the pack, with 0 false flags.
- Drafted partner messages (English and Spanish), the chase list with reminders, and the decision log with a CSV download.
- Unique people by ZIP, and the change against October, from the pack's real visit file.
- A run stamp that fingerprints the input and the rules. The same input always gives the identical page.

**Faked or stubbed for the demo:**

- **The Airtable base is ours, not MCFB's.** We loaded the pack's files into our own base. Its export matches the pack row for row.
- **Partner history from June to October is invented** (`checker/example/partner_history_EXAMPLE.csv`, made by `make_example_history.py`). It's labeled "example" on the page and feeds no check or total.
- **Decisions are kept in a local file** (`checker/decisions.jsonl`), with no sign-in. "Who" is whatever name is typed.
- **The Spanish drafts were written by Claude** and need review by a Spanish speaker before use.
- **The page ran on a laptop over a private network**, not on a hosted server.
- **The list of days with no distributions** (Thanksgiving) is typed in, because the pack's calendar only covers December.

**Data:** all invented, from the event's builder pack. It's in `builder-pack/data/` and described in `builder-pack/data-README.md`. No names, and no records about neighbors.

## How it works

Claude Code built all of it with me in one day, from an iPad. At run time, Claude is deliberately not in the loop for numbers: "same answer, whoever runs it" means the figures come from fixed SQL rules, so no model computes or changes a number.

- `fetch.py` pulls three Airtable tables with a read-only token.
- `checks.sql` (DuckDB) holds every rule. Where one typo explains several mismatches, staff see one flag with the real cause.
- `page.py` lays out the page, and `serve.py` serves it live, records decisions and serves the deck.

## What the food bank would need to use this

- **Airtable:** a personal access token from someone with access to the partner reports base, with only `data.records:read` and `schema.bases:read`, limited to that base. The field names need to match the pack's columns, or a short mapping file.
- **Link2Feed:** the de-identified visit export (person key, date, partner, home ZIP) each month, for unique people by ZIP.
- **Who runs it:** the Programs Manager opens a page once a month, a few days before totals are due to leadership on the 8th. No commands.
- **Owner:** a named person on the Programs team, as MCFB requires for any tool.
- **Answers to two open questions:** how leaders want a flag explained, and whether "late" means after the 3rd or only "missing" after the 8th.

## What we'd build next

1. **Point it at MCFB's own Airtable and history:** compare each partner and ZIP with last month and last year, and flag partners who are often late, from real data.
2. **The three outgoing files:** totals for leadership (8th), the Houston Food Bank survey (10th) and the ZIP-level file (15th), plus hosting behind a sign-in so the decision log is shared.

## Team

- Connor Leisz: everything, with Claude Code
