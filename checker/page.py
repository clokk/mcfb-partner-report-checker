"""The checker's page: a sidebar app that fits one laptop screen.

Layout only. Every number on it comes from the views in checks.sql.
"""

import html
import json
import pathlib

CHECKS = {
    # check_id: (label, group, short action)
    "extra_zeros": ("Extra zeros", "typo", "Confirm the real number"),
    "swapped": ("Fields swapped", "typo", "Confirm the swap"),
    "ages_dont_add_up": ("Ages don't add up", "sum", "Ask which is right"),
    "ethnicity_doesnt_add_up": ("Ethnicity doesn't add up", "sum", "Ask which is right"),
    "zip_total_doesnt_match": ("ZIPs don't add up", "sum", "Fix the ZIP split"),
    "blank_not_zero": ("Blank, not zero", "blank", "Ask: 0 or unknown?"),
    "duplicate": ("Sent twice", "dup", "Keep one copy"),
    "zip_outside_area": ("ZIP outside area", "where", "Check the ZIP"),
    "date_matches_no_distribution": ("No distribution that day", "where", "Check the date"),
}
DECISIONS = {"ok": "Confirmed with partner", "fixed": "Corrected in Airtable", "fine": "Not a problem", "cleared": "Cleared"}


def partner_draft(f):
    """A message a staff member can review and send. Fixed wording per check; nothing is sent."""
    a, b = f["a_value"], f["b_value"]
    a_n = a if f["check_id"] == "zip_outside_area" else num(a)
    b_n = num(b)
    hi = f'Hi {f["label"]}, this is the MCFB programs team. About your November report ({f["report_id"]}): '
    body = {
        "extra_zeros": f"it shows {a_n} people served, but your age groups add up to {b_n}. Did you mean {b_n}?",
        "swapped": f"it shows {a_n} households and {b_n} people served. Could these be switched, {b_n} households and {a_n} people?",
        "ages_dont_add_up": f"your age groups add up to {a_n}, but people served is {b_n}. Which number is right?",
        "ethnicity_doesnt_add_up": f"the ethnicity counts add up to {a_n}, but people served is {b_n}. Which number is right?",
        "zip_total_doesnt_match": f"people by ZIP add up to {a_n}, but people served is {b_n}. Could you check the ZIP breakdown?",
        "blank_not_zero": f"{a_n} were left blank. Were these 0, or not counted this month?",
        "duplicate": f"we received it twice with the same numbers (also as {a_n}). We'll count it once unless they were meant to be two reports.",
        "zip_outside_area": f"it lists {b_n} people in ZIP {a_n}, which is outside our service area. Is that ZIP correct?",
        "date_matches_no_distribution": f"the market is dated {a_n} ({b_n}). Could you confirm the date of the market?",
    }.get(f["check_id"], "could you take a second look at the numbers?")
    return hi + body + " Just reply here and we'll update it. Thank you!"


ES_WORDS = {"veterans": "veteranos", "Asian (ethnicity)": "origen asiático", "Black (ethnicity)": "afroamericanos",
            "Hispanic (ethnicity)": "hispanos", "White (ethnicity)": "blancos", "Other (ethnicity)": "otros orígenes",
            "households": "hogares", "people served": "personas atendidas", "ages 0-17": "edades 0 a 17",
            "ages 18-64": "edades 18 a 64", "ages 65+": "65 años o más", " and ": " y "}
ES_DAYS = {"Mon": "lunes", "Tue": "martes", "Wed": "miércoles", "Thu": "jueves", "Fri": "viernes", "Sat": "sábado", "Sun": "domingo"}
ES_MONTHS = {"Nov": "noviembre", "Dec": "diciembre", "Oct": "octubre"}
ES_HOLIDAYS = {"Thanksgiving Day": "Día de Acción de Gracias"}


def es_words(s):
    for en, es in ES_WORDS.items():
        s = s.replace(en, es)
    return s


def es_date(s):  # "Thu Nov 26" -> "jueves 26 de noviembre"
    parts = s.split()
    return f"{ES_DAYS.get(parts[0], parts[0])} {parts[2]} de {ES_MONTHS.get(parts[1], parts[1])}" if len(parts) == 3 else s


def partner_draft_es(f):
    """Spanish version of partner_draft. Fixed wording; have a Spanish speaker review it before use."""
    a, b = f["a_value"], f["b_value"]
    a_n = a if f["check_id"] == "zip_outside_area" else num(a)
    b_n = num(b)
    hi = (f'Hola, {f["label"]}. Le escribe el equipo de programas del Banco de Alimentos del Condado de Montgomery. '
          f'Sobre su informe de noviembre ({f["report_id"]}): ')
    body = {
        "extra_zeros": f"indica {a_n} personas atendidas, pero sus grupos de edad suman {b_n}. ¿Quiso decir {b_n}?",
        "swapped": f"indica {a_n} hogares y {b_n} personas atendidas. ¿Es posible que estén invertidos, es decir, {b_n} hogares y {a_n} personas?",
        "ages_dont_add_up": f"sus grupos de edad suman {a_n}, pero las personas atendidas son {b_n}. ¿Cuál de los dos es el correcto?",
        "ethnicity_doesnt_add_up": f"los conteos por origen suman {a_n}, pero las personas atendidas son {b_n}. ¿Cuál de los dos es el correcto?",
        "zip_total_doesnt_match": f"las personas por código postal suman {a_n}, pero las personas atendidas son {b_n}. ¿Podría revisar el desglose por código postal?",
        "blank_not_zero": f"quedaron en blanco: {es_words(a_n)}. ¿Eran 0, o no se contaron este mes?",
        "duplicate": f"lo recibimos dos veces con los mismos números (también como {a_n}). Lo contaremos una sola vez, a menos que fueran dos informes distintos.",
        "zip_outside_area": f"indica {b_n} personas en el código postal {a_n}, que está fuera de nuestra área de servicio. ¿Es correcto ese código postal?",
        "date_matches_no_distribution": f"el mercado aparece con fecha del {es_date(a_n)} ({ES_HOLIDAYS.get(b_n, b_n)}). ¿Podría confirmar la fecha del mercado?",
    }.get(f["check_id"], "¿podría revisar los números?")
    return hi + body + " Responda a este mensaje y lo actualizamos. ¡Gracias!"


def chase_es(c):
    return (f'Hola, {c["label"]}. Le escribe el equipo de programas del Banco de Alimentos del Condado de Montgomery. '
            'Aún no hemos recibido su informe mensual de noviembre, que vencía el jueves 3 de diciembre. '
            '¿Podría enviarlo esta semana por el formulario de Airtable de siempre? Si no atendieron a nadie en '
            'noviembre, envíe el formulario con ceros para que lo sepamos. Gracias por todo lo que hacen.')


def draft_block(en, es):
    return (f'<p class=draft lang=en>{esc(en)}</p><p class=draft lang=es>{esc(es)}</p>'
            f'<button class=copy data-en="{esc(en)}" data-es="{esc(es)}">{COPY_ICON}<span>Copy message</span></button>')


COPY_ICON = ('<svg width=14 height=14 viewBox="0 0 24 24" fill=none stroke=currentColor stroke-width=2 '
             'stroke-linecap=round stroke-linejoin=round aria-hidden=true><rect x=9 y=9 width=13 height=13 rx=2></rect>'
             '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>')


def copy_button(text):
    return f'<button class=copy data-text="{esc(text)}">{COPY_ICON}<span>Copy message</span></button>'


GROUPS = {"typo": "Typo", "sum": "Sums", "blank": "Blank", "dup": "Duplicate", "where": "Where / when"}


def esc(v):
    return html.escape("" if v is None else str(v))


def num(v):
    s = "" if v is None else str(v)
    return f"{int(s):,}" if s.lstrip("-").isdigit() else s


def rows(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def render(con, source_label, stamp, decisions=()):
    flags = rows(con, """
        SELECT f.report_id, f.partner_id, p.label, f.check_id, f.reason, f.next_step,
               e.a_label, e.a_value, e.b_label, e.b_value, r.report_kind
        FROM report_flags f
        LEFT JOIN flag_evidence e USING (report_id, check_id)
        LEFT JOIN partners p USING (partner_id)
        LEFT JOIN reports r USING (report_id)
        ORDER BY f.partner_id, f.report_id, f.check_id""")
    chase = rows(con, "SELECT * FROM chase_list")
    status = rows(con, "SELECT partner_id, label, report_kind, status, received, reports_due, last_submitted FROM reporting_status ORDER BY partner_id")
    totals = rows(con, "SELECT * FROM month_totals")
    owed = con.execute("SELECT sum(reports_due) FROM expected").fetchone()[0]
    received = con.execute("SELECT count(*) FROM reports").fetchone()[0]
    partners_in = con.execute("SELECT count(*) FROM reporting_status WHERE status <> 'missing'").fetchone()[0]
    partners_owed = con.execute("SELECT count(*) FROM reporting_status").fetchone()[0]
    st = {}
    for s in status:
        st[s["status"]] = st.get(s["status"], 0) + 1
    by_check = {}
    for f in flags:
        by_check[f["check_id"]] = by_check.get(f["check_id"], 0) + 1

    latest = {}
    for d in decisions:  # oldest first, so the last one wins
        latest[f'{d["report_id"]}:{d["check_id"]}'] = d["decision"]

    # --- Review tab ---
    filter_chips = "".join(
        f'<button class="chip" data-filter="{g}"><i class="dot {g}"></i>{esc(name)}</button>'
        for g, name in GROUPS.items() if any(CHECKS[f["check_id"]][1] == g for f in flags))
    review_rows = []
    for f in flags:
        label, group, action = CHECKS.get(f["check_id"], (f["check_id"], "sum", ""))
        b = (f'<span class=vs>vs</span><span class=ev><em>{esc(f["b_label"])}</em><b>{esc(num(f["b_value"]))}</b></span>'
             if f["b_label"] else "")
        key = f'{f["report_id"]}:{f["check_id"]}'
        review_rows.append(f"""
<tr class="flag{' done' if latest.get(key, 'cleared') != 'cleared' else ''}" data-group="{group}" data-key="{esc(key)}" data-report="{esc(f["report_id"])}" data-check="{esc(f["check_id"])}" data-partner="{esc(f["partner_id"])}" data-evidence="{esc(f["a_label"])} {esc(f["a_value"])}{' vs ' + esc(f["b_label"]) + ' ' + esc(f["b_value"]) if f["b_label"] else ''}">
 <td><b class=mono>{esc(f["report_id"])}</b><div class=sub>{esc(f["partner_id"])} · {esc(f["report_kind"])}</div></td>
 <td><span class="tag {group}">{esc(label)}</span></td>
 <td class=evcell><span class="ev bad"><em>{esc(f["a_label"])}</em><b>{esc(f["a_value"] if f["check_id"] == "zip_outside_area" else num(f["a_value"]))}</b></span>{b}</td>
 <td class=action>{esc(action)}</td>
 <td class=decide>{"".join(f'<button data-d="{d}" title="{DECISIONS[d]}"' + (' class=on' if latest.get(key) == d else '') + f'>{n}</button>' for d, n in (("ok", "Confirmed"), ("fixed", "Fixed"), ("fine", "Fine")))}</td>
</tr>
<tr class="more" data-group="{group}"><td></td><td colspan=4><div class=why>{esc(f["reason"])} <span class=next>→ {esc(f["next_step"])}</span></div>
 <div class=pdraft><div class=drafts>{draft_block(partner_draft(f), partner_draft_es(f))}</div></div></td></tr>""")

    # --- Chase tab ---
    chase_cards = "".join(f"""
<div class=card>
 <div class=cardhead><b class=mono>{esc(c["partner_id"])}</b><span class=sub>{esc(c["label"])} · {esc(c["report_kind"])}</span>
  <span class="tag {'blank' if c['on_link2feed'] else 'typo'}">{'Pull from Link2Feed' if c['on_link2feed'] else 'Remind'}</span></div>
 {draft_block(c["draft_message"], chase_es(c)) if c["draft_message"] else '<p class=sub>MCFB pulls these numbers itself.</p>'}
</div>""" for c in chase) or '<p class=sub>Everyone who owes a report has sent one.</p>'

    # --- Who's reported: history (Jun-Oct invented, November real) ---
    hist_file = pathlib.Path(__file__).parent / "example" / "partner_history_EXAMPLE.csv"
    history = {}
    if hist_file.exists():
        for h in rows(con, f"""
            SELECT partner_id, reporting_month AS m, submitted_on AS d, status AS s, true AS ex
            FROM read_csv('{hist_file}', all_varchar=true)
            UNION ALL
            SELECT partner_id, '2026-11', strftime(last_submitted, '%Y-%m-%d'), status, false
            FROM reporting_status
            ORDER BY partner_id, m"""):
            history.setdefault(h["partner_id"], []).append(
                {"m": h["m"], "d": h["d"] or "", "s": h["s"], "ex": h["ex"]})
    labels = {s["partner_id"]: f'{s["label"]} · {s["report_kind"]}' for s in status}
    repeat_late = {pid for pid, ms in history.items() if sum(x["s"] != "on time" for x in ms) >= 3}
    hist_json = json.dumps({pid: {"label": labels.get(pid, ""), "months": ms, "repeat": pid in repeat_late}
                            for pid, ms in history.items()}).replace("</", "<\\/")

    # --- Who's reported tab ---
    tiles = "".join(
        f'<div class="tile {s["status"].replace(" ", "")}{" rl" if s["partner_id"] in repeat_late else ""}" data-pid="{esc(s["partner_id"])}" title="{esc(s["partner_id"])} · {esc(s["report_kind"])} · '
        f'{esc(s["status"])}{" · " + str(s["last_submitted"]) if s["last_submitted"] else ""}">'
        f'{esc(s["partner_id"][2:])}</div>'
        for s in status)

    # --- People by ZIP tab ---
    up = rows(con, "SELECT * FROM unique_people_summary")[0]
    upz = rows(con, "SELECT * FROM unique_people_by_zip_vs_prev")
    prev_total = con.execute("SELECT count(*) FROM prev_person_zip").fetchone()[0]

    def change_cell(z):
        if z["prev_people"] is None:
            return '<td class=num><span class=sub>new</span></td>'
        c, pct = z["change"], z["change_pct"]
        cls = "up" if c > 0 else "down" if c < 0 else "flat"
        small = z["prev_people"] < 30
        note = '<span class=sub title="Fewer than 30 people last month: percentages swing a lot"> small</span>' if small else ""
        return (f'<td class="num chg {cls}">{"▲" if c > 0 else "▼" if c < 0 else "–"} {abs(c):,}'
                f'<span class=sub> ({pct:+.0f}%){note}</span></td>')
    top = max([z["unique_people"] for z in upz] or [1])
    over = up["sum_of_partner_uniques"] - up["unique_people"] if up["unique_people"] else 0
    over_pct = 100 * over / up["unique_people"] if up["unique_people"] else 0
    zip_rows = "".join(
        f'<tr><td class=mono>{esc(z["zip"])}</td><td>{esc(z["town"] or "")}</td>'
        f'<td class=num>{z["unique_people"]:,}</td>'
        f'<td style="width:38%"><div class=zbar><div style="width:{100 * z["unique_people"] / top:.1f}%"></div></div></td>'
        f'<td class=num>{z["visits"]:,}</td>'
        + change_cell(z) +
        f'<td>{"" if z["in_area"] else ("<span class=\"tag blank\">No ZIP given</span>" if z["in_area"] is None else "<span class=\"tag typo\">Outside area</span>")}</td></tr>'
        for z in upz)

    # --- Totals tab ---
    t_all, t_clean = totals[0], totals[1]
    held = t_all["people_served_visits"] - t_clean["people_served_visits"]
    typo_people = con.execute("""SELECT coalesce(sum(r.total_individuals), 0) FROM reports r
        WHERE r.report_id IN (SELECT report_id FROM report_flags WHERE check_id = 'extra_zeros')""").fetchone()[0]
    pct_clean = 100 * t_clean["people_served_visits"] / t_all["people_served_visits"] if t_all["people_served_visits"] else 0

    log_rows = "".join(
        f'<tr><td class=sub>{esc(d["at"])}</td><td>{esc(d.get("by") or "—")}</td>'
        f'<td><b class=mono>{esc(d["report_id"])}</b><div class=sub>{esc(d.get("partner_id", ""))}</div></td>'
        f'<td><span class="tag {CHECKS.get(d["check_id"], ("", "sum", ""))[1]}">{esc(CHECKS.get(d["check_id"], (d["check_id"],))[0])}</span></td>'
        f'<td class=mono style="font-weight:400;font-size:13px">{esc(d.get("evidence", ""))}</td>'
        f'<td><b>{esc(DECISIONS.get(d["decision"], d["decision"]))}</b></td></tr>'
        for d in reversed(list(decisions))) or '<tr><td colspan=6 class=sub>No decisions yet. Use Confirmed / Fixed / Fine on Needs review.</td></tr>'
    open_count = sum(1 for f in flags if latest.get(f'{f["report_id"]}:{f["check_id"]}', 'cleared') == 'cleared')

    nav = [
        ("review", "Needs review", open_count, "warn"),
        ("chase", "Still owed", len(chase), "warn"),
        ("status", "Who's reported", f'{partners_in}/{partners_owed}', ""),
        ("people", "People by ZIP", f'{up["unique_people"]:,}', ""),
        ("log", "Decision log", len(decisions), ""),
        ("totals", "Totals", "", ""),
        ("about", "How it works", "", ""),
    ]
    nav_html = "".join(
        f'<a href="#{k}" data-tab="{k}"><span>{esc(n)}</span>{f"<em class={c}>{esc(v)}</em>" if v != "" else ""}</a>'
        for k, n, v, c in nav)

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Partner reports · November 2026</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Bodoni+Moda:ital,wght@1,500&family=JetBrains+Mono:wght@400;600&family=League+Spartan:wght@500;600&family=Source+Serif+4:ital,wght@0,400;0,600;1,400&display=swap" rel="stylesheet">
<style>
 :root {{ --paper:#F8F5EC; --stripe:#EAE9DD; --rule:#D9D5C6; --ink:#111; --muted:#6B6A63; --navy:#00205B;
         --green:#1A5E3D; --burgundy:#971F2C; --amber:#8A5A00;
         --mono:'JetBrains Mono',ui-monospace,monospace; --label:'League Spartan',system-ui,sans-serif;
         --serif:'Source Serif 4',Georgia,serif; }}
 * {{ box-sizing:border-box; }}
 html, body {{ height:100%; margin:0; }}
 body {{ display:grid; grid-template-columns:232px 1fr; background:var(--paper); color:var(--ink); font:15px/1.4 var(--serif); }}
 aside {{ border-right:1px solid var(--rule); padding:22px 16px; display:flex; flex-direction:column; gap:18px; background:#F3EFE2; }}
 .brand {{ font:italic 500 22px/1.1 'Bodoni Moda',serif; }}
 .brand small {{ display:block; font:600 10px/1.6 var(--label); letter-spacing:.14em; text-transform:uppercase; color:var(--muted); margin-top:6px; font-style:normal; }}
 nav {{ display:flex; flex-direction:column; gap:2px; }}
 nav a {{ display:flex; justify-content:space-between; align-items:center; padding:8px 10px; border-radius:6px; color:var(--ink); text-decoration:none; font:500 14px var(--label); letter-spacing:.02em; }}
 nav a:hover {{ background:var(--stripe); }}
 nav a.on {{ background:var(--navy); color:#fff; }}
 nav em {{ font:600 12px var(--mono); font-style:normal; padding:1px 7px; border-radius:999px; background:var(--stripe); color:var(--ink); }}
 nav em.warn {{ background:#F3D9D6; color:var(--burgundy); }}
 nav a.on em {{ background:rgba(255,255,255,.18); color:#fff; }}
 .live {{ margin-top:auto; font:500 11px/1.5 var(--label); letter-spacing:.06em; color:var(--muted); }}
 .live b {{ color:var(--green); }} .live.err b {{ color:var(--burgundy); }}
 .live i {{ display:inline-block; width:7px; height:7px; border-radius:50%; background:var(--green); margin-right:6px; vertical-align:1px; }}
 .live.err i {{ background:var(--burgundy); }}
 main {{ display:flex; flex-direction:column; min-height:0; height:100vh; padding:16px 26px 10px; }}
 .kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-bottom:12px; }}
 .kpi {{ border:1px solid var(--rule); border-radius:8px; padding:8px 14px; background:#FBF9F3; }}
 .kpi b {{ display:block; font:600 24px/1.1 var(--mono); font-variant-numeric:tabular-nums; }}
 .kpi span {{ font:500 11px var(--label); letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }}
 .kpi.warn b {{ color:var(--burgundy); }}
 section {{ display:none; flex:1; min-height:0; overflow:auto; }}
 section.on {{ display:block; }}
 section:focus {{ outline:none; }}
 h2 {{ font:italic 500 20px 'Bodoni Moda',serif; margin:0 0 4px; }}
 .lede {{ color:var(--muted); font-style:italic; margin:0 0 8px; font-size:14px; }}
 .chips {{ display:flex; gap:6px; margin-bottom:6px; flex-wrap:wrap; }}
 .chip {{ font:500 12px var(--label); letter-spacing:.04em; border:1px solid var(--rule); background:#fff; border-radius:999px; padding:4px 10px; cursor:pointer; }}
 .chip.on {{ border-color:var(--navy); color:var(--navy); background:#E9EDF5; }}
 .dot {{ display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:6px; }}
 .typo {{ --c:var(--burgundy); --bg:#F6E3E0; }} .sum {{ --c:var(--amber); --bg:#F6ECD6; }}
 .blank {{ --c:var(--navy); --bg:#E4E9F2; }} .dup {{ --c:#5B3A7A; --bg:#ECE4F2; }} .where {{ --c:var(--green); --bg:#E1EEE6; }}
 .dot {{ background:var(--c); }}
 .tag {{ display:inline-block; font:600 11px var(--label); letter-spacing:.05em; text-transform:uppercase; color:var(--c); background:var(--bg); border-radius:4px; padding:3px 7px; white-space:nowrap; }}
 table {{ width:100%; border-collapse:collapse; }}
 th {{ text-align:left; font:500 11px var(--label); letter-spacing:.08em; text-transform:uppercase; color:var(--muted); padding:6px 10px; border-bottom:1px solid var(--rule); position:sticky; top:0; background:var(--paper); }}
 td {{ padding:5px 10px; border-bottom:1px solid #ECE8DB; vertical-align:middle; }}
 tr.flag {{ cursor:pointer; }} tr.flag:hover td {{ background:#F1EEE3; }}
 tr.more {{ display:none; }} tr.more.open {{ display:table-row; }}
 tr.more td {{ font-size:14px; color:#333; padding-top:0; background:#F1EEE3; }}
 .next {{ color:var(--navy); }}
 .mono {{ font-family:var(--mono); font-weight:600; }}
 .sub {{ font:12px var(--label); color:var(--muted); letter-spacing:.02em; }}
 .evcell {{ white-space:nowrap; }}
 .ev {{ display:inline-flex; flex-direction:column; line-height:1.15; }}
 .ev em {{ font:500 10px var(--label); letter-spacing:.08em; text-transform:uppercase; color:var(--muted); font-style:normal; }}
 .ev b {{ font:600 15px var(--mono); font-variant-numeric:tabular-nums; }}
 .ev.bad b {{ color:var(--burgundy); }}
 .vs {{ font:italic 13px var(--serif); color:var(--muted); margin:0 12px; }}
 .action {{ font-size:14px; }}
 .decide {{ white-space:nowrap; text-align:right; }}
 .decide button {{ font:500 11px var(--label); letter-spacing:.04em; border:1px solid var(--rule); background:#fff; padding:4px 8px; cursor:pointer; color:var(--muted); }}
 .decide button:first-child {{ border-radius:5px 0 0 5px; }} .decide button:last-child {{ border-radius:0 5px 5px 0; }}
 .decide button + button {{ border-left:0; }}
 .decide button.on {{ background:var(--navy); border-color:var(--navy); color:#fff; }}
 tr.flag.done td:not(.decide) {{ opacity:.45; }}
 .cards {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:14px; }}
 .card {{ border:1px solid var(--rule); border-radius:8px; padding:14px 16px; background:#FBF9F3; }}
 .cardhead {{ display:flex; gap:8px; align-items:baseline; flex-wrap:wrap; }}
 .cardhead .tag {{ margin-left:auto; }}
 .draft {{ border-left:3px solid var(--navy); padding:4px 0 4px 12px; margin:12px 0; font-size:14px; }}
 .copy:hover {{ background:#E9EDF5; }}
 .copy.done {{ border-color:var(--green); color:var(--green); }}
 .copy {{ display:inline-flex; align-items:center; gap:6px; font:500 12px var(--label); letter-spacing:.04em; border:1px solid var(--navy); color:var(--navy); background:transparent; border-radius:5px; padding:5px 10px; cursor:pointer; }}
 .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(46px,1fr)); gap:6px; }}
 .tile {{ font:600 12px var(--mono); text-align:center; padding:9px 0; border-radius:5px; background:#E1EEE6; color:var(--green); }}
 .tile.late {{ background:#F6ECD6; color:var(--amber); }}
 .tile.missing {{ background:var(--burgundy); color:#fff; }}
 .legend {{ display:flex; gap:16px; margin:0 0 12px; font:500 12px var(--label); color:var(--muted); }}
 .legend i {{ display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:6px; vertical-align:-1px; }}
 .tile {{ cursor:pointer; position:relative; }}
 .tile.sel {{ outline:2px solid var(--navy); outline-offset:1px; }}
 .tile.rl::after, .rldot {{ content:''; position:absolute; top:3px; right:3px; width:6px; height:6px; border-radius:50%; background:var(--navy); }}
 .rldot {{ position:static; display:inline-block; margin-right:6px; vertical-align:1px; }}
 .hist {{ margin-top:16px; border:1px solid var(--rule); border-radius:8px; background:#FBF9F3; padding:12px 16px; }}
 .exnote {{ font-size:13px; color:#5B3A7A; background:#ECE4F2; border-radius:5px; padding:5px 10px; margin-bottom:10px; }}
 .exnote b {{ font:600 11px var(--label); letter-spacing:.08em; text-transform:uppercase; margin-right:6px; }}
 .hhead {{ display:flex; gap:10px; align-items:baseline; margin-bottom:10px; flex-wrap:wrap; }}
 .strip {{ display:grid; grid-template-columns:repeat(6,1fr); gap:8px; max-width:760px; }}
 .mo {{ border-radius:6px; padding:7px 9px; background:#E1EEE6; color:var(--green); }}
 .mo.late {{ background:#F6ECD6; color:var(--amber); }} .mo.missing {{ background:var(--burgundy); color:#fff; }}
 .mo b {{ display:block; font:600 12px var(--label); letter-spacing:.06em; text-transform:uppercase; }}
 .mo span {{ font:12px var(--mono); }}
 .mo em {{ display:block; font:500 9px var(--label); letter-spacing:.1em; text-transform:uppercase; font-style:normal; opacity:.7; margin-top:2px; }}
 .mo.real {{ box-shadow:0 0 0 2px var(--ink) inset; }}
 .chg {{ white-space:nowrap; font:600 13px var(--mono); }}
 .chg.up {{ color:var(--green); }} .chg.down {{ color:var(--burgundy); }} .chg.flat {{ color:var(--muted); }}
 .chg .sub {{ font-weight:400; }}
 .zbar {{ height:10px; background:#ECE8DB; border-radius:5px; overflow:hidden; }}
 .zbar div {{ height:100%; background:var(--navy); }}
 td.num, th.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
 .big {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; max-width:820px; }}
 .big .kpi b {{ font-size:34px; }}
 .bar {{ height:14px; border-radius:7px; background:#F3D9D6; overflow:hidden; margin:18px 0 6px; max-width:820px; }}
 .bar div {{ height:100%; background:var(--green); }}
 .rules {{ max-width:720px; }} .rules li {{ margin:6px 0; }}
 .langs {{ font:500 11px var(--label); letter-spacing:.06em; text-transform:uppercase; color:var(--muted); display:flex; flex-direction:column; gap:4px; }}
 .langs span {{ display:flex; }}
 .langs button {{ flex:1; font:500 12px var(--label); border:1px solid var(--rule); background:#fff; padding:5px 0; cursor:pointer; text-transform:none; }}
 .langs button:first-child {{ border-radius:5px 0 0 5px; }} .langs button:last-child {{ border-radius:0 5px 5px 0; border-left:0; }}
 .langs button.on {{ background:var(--navy); border-color:var(--navy); color:#fff; }}
 body[data-lang=en] .draft[lang=es], body[data-lang=es] .draft[lang=en] {{ display:none; }}
 .drafts {{ flex:1; display:flex; gap:12px; align-items:flex-end; }} .drafts .draft {{ flex:1; margin:0; }}
 .card .drafts {{ flex-direction:column; align-items:flex-start; margin-top:12px; }}
 .why {{ margin:4px 0 8px; }}
 .pdraft {{ display:flex; gap:12px; align-items:flex-end; margin-bottom:6px; }}
 .pdraft .draft {{ margin:0; flex:1; }}
 .pdraft .copy {{ flex:none; }}
 .who {{ font:500 11px var(--label); letter-spacing:.06em; text-transform:uppercase; color:var(--muted); display:flex; flex-direction:column; gap:4px; }}
 .who input {{ font:14px var(--serif); padding:6px 8px; border:1px solid var(--rule); border-radius:5px; background:#fff; text-transform:none; }}
 .dl {{ font:500 12px var(--label); color:var(--navy); margin-left:8px; font-style:normal; }}
 .decide button.busy {{ opacity:.5; }}
 .stamp {{ font:12px var(--mono); color:var(--muted); margin-top:18px; }}
 @media (max-width: 900px) {{ body {{ grid-template-columns:1fr; }} aside {{ flex-direction:row; flex-wrap:wrap; align-items:center; padding:12px; }} nav {{ flex-direction:row; flex-wrap:wrap; }} .live {{ margin:0; }} main {{ height:auto; }} .kpis {{ grid-template-columns:repeat(2,1fr); }} }}
</style></head>
<body data-lang=en>
<aside>
 <div class=brand>Partner reports<small>MCFB · November 2026<br>Partners due Dec 3 · totals to leadership Dec 8</small></div>
 <nav>{nav_html}</nav>
 <div class=langs>Drafts in<span><button data-lang=en class=on>English</button><button data-lang=es>Español</button></span></div>
 <label class=who>Deciding as<input id=who placeholder="Your name" autocomplete=name></label>
 <!--STATUS--><div class=live><i></i><b>{esc(source_label)}</b></div><!--/STATUS-->
</aside>
<main>
 <div class=kpis>
  <div class=kpi><b>{partners_in}<small style="font-size:14px;color:var(--muted)">/{partners_owed}</small></b><span>Partners reported · {received} reports</span></div>
  <div class="kpi warn"><b>{len({f["report_id"] for f in flags})}</b><span>Need a person</span></div>
  <div class="kpi warn"><b>{st.get("missing", 0)}</b><span>Still owed</span></div>
  <div class=kpi><b>{st.get("late", 0)}</b><span>In after Dec 3 due date</span></div>
 </div>

 <section id=review>
  <h2>Needs review <span class=sub style="font-style:normal">· click a row for why and a draft to the partner</span></h2>
  <div class=chips><button class="chip on" data-filter="all">All</button>{filter_chips}</div>
  <table><thead><tr><th>Report</th><th>Check</th><th>What disagrees</th><th>Next step</th><th style="text-align:right">Decision</th></tr></thead>
  <tbody>{"".join(review_rows)}</tbody></table>
 </section>

 <section id=chase>
  <h2>Still owed</h2>
  <p class=lede>Drafts are not sent. Review, copy, and send from your own phone or email.</p>
  <div class=cards>{chase_cards}</div>
 </section>

 <section id=status>
  <h2>Who's reported</h2>
  <p class=lede>Every partner that owes a November report. Click one for their last six months.</p>
  <div class=legend><span><i style="background:#E1EEE6"></i>On time ({st.get("on time", 0)})</span><span><i style="background:#F6ECD6"></i>After Dec 3 ({st.get("late", 0)})</span><span><i style="background:var(--burgundy)"></i>Missing ({st.get("missing", 0)})</span><span><b class=rldot></b>Repeat late, 3+ of 6 months ({len(repeat_late)}) · example</span></div>
  <div class=grid>{tiles}</div>
  <div class=hist id=hist>
   <div class=exnote><b>Example</b> June to October are invented for this demo. The pack has November only; with real Airtable history this view needs no changes.</div>
   <div id=histbody class=sub>Click a partner to see their last six months.</div>
  </div>
 </section>

 <section id=totals>
  <h2>November totals</h2>
  <p class=lede>People served counts visits, not unique people.</p>
  <div class=big>
   <div class=kpi><b>{t_all["people_served_visits"]:,}</b><span>People served · as received ({t_all["reports"]} reports)</span></div>
   <div class=kpi><b style="color:var(--green)">{t_clean["people_served_visits"]:,}</b><span>Ready to report now · {t_clean["reports"]} clean reports</span></div>
   <div class=kpi><b>{t_all["households"]:,}</b><span>Households · as received</span></div>
   <div class=kpi><b style="color:var(--green)">{t_clean["households"]:,}</b><span>Households · ready to report now</span></div>
  </div>
  <div class=bar><div style="width:{pct_clean:.1f}%"></div></div>
  <div class=sub>{held:,} people served ({100 - pct_clean:.0f}% of the received total) sit in reports that need a person first. {typo_people:,} of that is two extra-zero typos alone.</div>
 </section>

 <section id=people>
  <h2>Unique people by ZIP <span class=sub style="font-style:normal">· November · the {up["partners"]} Link2Feed partners</span></h2>
  <div class=kpis style="margin-top:8px">
   <div class=kpi><b>{up["visits"]:,}</b><span>Visits</span></div>
   <div class=kpi><b style="color:var(--green)">{up["unique_people"]:,}</b><span>Distinct people · Oct {prev_total:,}</span></div>
   <div class=kpi><b>{up["people_at_several_partners"]:,}</b><span>Visited 2+ partners</span></div>
   <div class=kpi><b>{up["anonymous_visits"]:,}</b><span>Anonymous visits · not counted as people</span></div>
  </div>
  <p class=lede>Adding each partner's own unique count gives {up["sum_of_partner_uniques"]:,}: {over:,} too many ({over_pct:.0f}%), because people who visit several partners get counted at each.
   A person's ZIP is the one on their latest visit. Other partners report totals without IDs, so they can't be de-duplicated.</p>
  <table><thead><tr><th>ZIP</th><th>Town</th><th class=num>People</th><th></th><th class=num>Visits</th><th class=num>People vs Oct</th><th></th></tr></thead>
  <tbody>{zip_rows}</tbody></table>
 </section>

 <section id=log>
  <h2>Decision log <span class=sub style="font-style:normal">· {len(decisions)} decisions · {open_count} flags still open</span></h2>
  <p class=lede>Every decision, who made it and what the numbers were at the time. Kept by the checker, not written to Airtable.
   <a href="/decisions.csv" class=dl>Download CSV</a></p>
  <table><thead><tr><th>When</th><th>Who</th><th>Report</th><th>Check</th><th>Numbers then</th><th>Decision</th></tr></thead>
  <tbody>{log_rows}</tbody></table>
 </section>

 <section id=about>
  <h2>How it works</h2>
  <ul class=rules>
   <li>Every flag and number comes from fixed SQL rules (<code>checks.sql</code>). No AI model computes or changes a figure.</li>
   <li>Reads Airtable with a read-only key. Never writes to Airtable or Link2Feed.</li>
   <li>Partner IDs and totals only. Never sees a neighbor's name.</li>
   <li>A blank stays blank. It is never counted as zero.</li>
   <li>Decisions go to the checker's own log (who, when, the numbers at the time), never into Airtable. A person corrects the record in Airtable, and the next pull clears the flag.</li>
   <li>Partner messages are drafts. A person reviews and sends each one.</li>
  </ul>
  <div class=stamp>Run stamp · input {stamp["input"]} · rules {stamp["rules"]}<br>Same input and rules always give this same page.</div>
 </section>
</main>
<script>
const stampKey = {json.dumps(stamp["input"])};
setInterval(async () => {{
  try {{ const r = await fetch('/stamp', {{ cache: 'no-store' }}); if (r.ok && (await r.text()).trim() !== stampKey) location.reload(); }} catch (e) {{}}
}}, 15000);
function show(tab) {{
  tab = document.getElementById(tab) ? tab : 'review';
  document.querySelectorAll('section').forEach(s => s.classList.toggle('on', s.id === tab));
  document.querySelectorAll('nav a').forEach(a => a.classList.toggle('on', a.dataset.tab === tab));
}}
document.querySelectorAll('nav a').forEach(a => a.onclick = e => {{
  e.preventDefault();
  history.replaceState(null, '', '#' + a.dataset.tab);
  show(a.dataset.tab);
}});
show(location.hash.slice(1));
window.scrollTo(0, 0);
document.querySelectorAll('.chip').forEach(c => c.onclick = () => {{
  document.querySelectorAll('.chip').forEach(x => x.classList.toggle('on', x === c));
  const g = c.dataset.filter;
  document.querySelectorAll('tr.flag').forEach(r => r.style.display = (g === 'all' || r.dataset.group === g) ? '' : 'none');
  document.querySelectorAll('tr.more').forEach(r => r.classList.remove('open'));
}});
document.querySelectorAll('tr.flag').forEach(r => {{
  r.onclick = e => {{ if (!e.target.closest('button')) r.nextElementSibling.classList.toggle('open'); }};
  r.querySelectorAll('.decide button').forEach(b => {{
    b.onclick = async () => {{
      const decision = b.classList.contains('on') ? 'cleared' : b.dataset.d;
      b.classList.add('busy');
      try {{
        const res = await fetch('/decide', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ report_id: r.dataset.report, check_id: r.dataset.check, partner_id: r.dataset.partner,
            decision, by: who.value.trim(), evidence: r.dataset.evidence, input_stamp: stampKey }}) }});
        if (!res.ok) throw new Error(res.status);
        location.reload();
      }} catch (e) {{
        b.classList.remove('busy'); b.title = 'Not saved: the live server is needed to record decisions';
        b.textContent = 'Not saved';
      }}
    }};
  }});
}});
const who = document.getElementById('who');
who.value = localStorage.getItem('who') || '';
who.oninput = () => localStorage.setItem('who', who.value);
const HISTORY = {hist_json};
const MONTHS = {{'2026-06':'Jun','2026-07':'Jul','2026-08':'Aug','2026-09':'Sep','2026-10':'Oct','2026-11':'Nov'}};
document.querySelectorAll('.tile').forEach(tile => tile.onclick = () => {{
  const pid = tile.dataset.pid, h = HISTORY[pid], body = document.getElementById('histbody');
  document.querySelectorAll('.tile').forEach(x => x.classList.toggle('sel', x === tile));
  if (!h) {{ body.textContent = 'No history for ' + pid + '.'; return; }}
  const bad = h.months.filter(m => m.s !== 'on time').length;
  const verdict = h.repeat
    ? `<span class="tag typo">Repeat late · late or missing ${{bad}} of ${{h.months.length}} months</span>`
    : `<span class="tag where">${{bad ? 'Late or missing ' + bad + ' of ' + h.months.length + ' months' : 'On time every month'}}</span>`;
  body.className = '';
  body.innerHTML = `<div class=hhead><b class=mono>${{pid}}</b><span class=sub>${{h.label}}</span>${{verdict}}</div>
    <div class=strip>${{h.months.map(m => `<div class="mo ${{m.s.replace(' ', '')}} ${{m.ex ? '' : 'real'}}">
      <b>${{MONTHS[m.m] || m.m}}</b><span>${{m.d ? m.d.slice(5).replace('-', '/') : 'none'}}</span><em>${{m.ex ? 'example' : 'real · Nov data'}}</em></div>`).join('')}}</div>`;
}});
function setLang(l) {{
  document.body.dataset.lang = l; localStorage.setItem('lang', l);
  document.querySelectorAll('.langs button').forEach(b => b.classList.toggle('on', b.dataset.lang === l));
}}
document.querySelectorAll('.langs button').forEach(b => b.onclick = () => setLang(b.dataset.lang));
setLang(localStorage.getItem('lang') || 'en');
document.querySelectorAll('.copy').forEach(b => b.onclick = async () => {{
  const label = b.querySelector('span'), text = b.dataset[document.body.dataset.lang] || b.dataset.en;
  let ok = false;
  try {{ if (navigator.clipboard && window.isSecureContext) {{ await navigator.clipboard.writeText(text); ok = true; }} }} catch (e) {{}}
  if (!ok) {{  // plain http over the tailnet: fall back to the older copy command
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, text.length);
    try {{ ok = document.execCommand('copy'); }} catch (e) {{}}
    ta.remove();
  }}
  label.textContent = ok ? 'Copied' : 'Select the text to copy';
  b.classList.toggle('done', ok);
  setTimeout(() => {{ label.textContent = 'Copy message'; b.classList.remove('done'); }}, 2000);
}});
</script>
</body></html>
"""
