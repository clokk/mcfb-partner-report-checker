# Demo video script: about 90 seconds (2 minutes max)

About 235 words at a natural pace. Times are targets. Practice once with a timer.

Setup before recording:
- Chrome tabs in this order: **deck** (`http://localhost:8767/deck`), **checker** (`http://localhost:8767/`), **Airtable** (Partner reports table, row R30113 visible).
- Type your name in **Deciding as** on the checker.
- Checker on the **Needs review** tab, English drafts.

---

**[Slide 1: title] · 0:00–0:08**
> Hi, I'm Connor Leisz, team Extra Zeros. I'm from Houston and co-founded Sixtop, which puts a restaurant's data in one place. I took on problem four: consistent monthly reporting for Montgomery County Food Bank.

**[Slide 2: the problem] · 0:08–0:20**
> Every month about ninety partners report who they served, and staff check it by eye. In the sample month, two partners typed two extra zeros, and November looked almost four times bigger than it was. The goal: one check that gives the same answer, whoever runs it.

**[Slide 3: "Live demo", then switch to the checker tab] · 0:20–1:05**
> Here's the checker: it reads their Airtable live through a read-only token and runs fixed rules. No AI touches a number.
>
> *(switch to the checker tab)* On the sample month, it caught all fifteen planted problems, with no false flags.
>
> *(click R30129)* Each flag shows the two numbers that disagree, and drafts a note to the partner, *(click Español)* in English or Spanish. *(click Confirmed)* A person decides, and it's logged. Nothing is written back to Airtable.
>
> *(People by ZIP)* And three thousand nine hundred visits are really eighteen hundred people. Adding each partner's own count overstates by twenty-two percent.
>
> *(switch to Airtable, change 189400 to 1894)* Now I fix the typo where it lives... *(back to the checker)* and the flag clears on its own.

**[Back to the deck: slide 4, how it works] · 1:05–1:18**
> Claude Code built it with me. The numbers stay in fixed rules, so the answer never depends on who runs it. It starts from exports they already have, uses IDs, not names, and nothing goes out without staff.

**[Slide 5: next] · 1:18–1:26**
> Next: point it at their real Airtable, and add last-year comparisons once the history is there.

**[Slide 6: the iPad, ending on the person] · 1:26–1:40**
> I built all of this today, from an iPad. It's not about the tools. For the Programs team, the monthly check goes from eyeballing ninety reports to deciding twelve flags, and anyone who runs it gets the same answer. Thank you!

---

After recording: set R30113 back to 189400 in Airtable, and clear the test decision if you don't want it in the log.

## If you're a finalist (live, longer)

In the live demo, also click a partner on Who's reported (P-044 is repeat-late) and say plainly that June to October are example data. Then use the backup slides after "Thank you". In order: how it works (diagram), what we learned (the Airtable connector versus a token, and don't change processes we don't understand), the numbers we checked, and the trade-offs and open questions. Ask the organizers how long the live demo is.
