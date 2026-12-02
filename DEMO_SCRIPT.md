# Live demo run sheet: ABC Life Pricing Desk, 31 March (about 6 minutes)

Before the session: start the app, open os.agno.com, start a **new chat with the ABC Life Pricing
Desk team**. Run the whole script once the night before; that session stays in the chat history
as a fallback if the venue Wi-Fi fails. Every figure below is asserted by `tests/test_tools.py`.

The story (slides 3 to 6): it is 31 March, the books close at midnight, and 10,000 term proposals
from the bank partners sit in the issuance queue. Every premium must reconcile to the approved
tables and to what the bank quoted, every one needs an explanation actuaries can trust, and
anything outside the basis is referred, not guessed.

Say once: *"The model picks the tools and writes the English. Python reads the approved tables.
Watch the tool calls."*

---

## 1. One proposal from the queue (2 min)

> Price proposal ABC-TL-204715 and explain the premium: male, 38, non-smoker, ₹1.5 crore sum
> assured, 30-year term, preferred class.

Expected (routes to the Term Pricing Agent):
- Base rate **1.62** per ₹1,000 a year → base-rate premium **₹24,300**
- Preferred class **0.85** → ₹20,655
- High sum assured rebate **0.92** (₹1 crore to under ₹2 crore band)
- **15,000 × 1.62 × 0.85 × 0.92 = 19,002.6 → ₹19,003 a year**, no GST (exempt since 22 Sep 2025)
- **How it differs from the base rate:** ₹5,297 (21.8%) below ₹24,300. Preferred class saves
  ₹3,645; the rebate saves ₹1,652. The two always add up to the total.

*Point at:* nobody told it the order; every number came from a table.

## 2. "Why do two 38-year-olds pay different premiums?" (1 min)

> The bank says another 38-year-old male non-smoker, same ₹1.5 crore for 30 years, was quoted
> ₹22,356. Why the difference?

Expected: prices ABC-TL-204716 at standard class: ₹22,356, which is ₹1,944 (8.0%) below the
base-rate premium, all from the rebate. The only factor that differs is underwriting class
(preferred 0.85 vs standard 1.00), worth ₹3,353 a year between the two.

## 3. The refusals (45 s)

> Now price a 58-year-old on a 30-year term, ₹1 crore, standard. And one who is an "occasional
> smoker", 34, ₹75 lakh, 25 years.

Expected: both refused **by Python**: maturity age 88 is above the limit of 85; "occasional" is
not a rated smoker category and goes to an underwriter. No estimate.

## 4. The whole queue (1.5 min): the 31 March moment

> Run the 31 March queue. How many are priced, how many are referred, and do they all reconcile
> to what the banks quoted?

Expected (`run_year_end_queue`, one Python pass, about a third of a second):
- **10,000 proposals: 9,744 priced, 9,651 reconcile to the quoted premium**
- **256 referred**: 87 smoker status not rated, 77 rated or sub-standard lives, 68 sum assured
  above ₹10 crore, 24 maturity age above 85
- **93 quoted premiums wrong**: 69 quoted without the high sum assured rebate, 24 quoted at
  standard class for a preferred life. **₹5,67,531 a year overcharged in total.**
- Annual premium priced ₹35.77 crore. Results file: `runs/year_end_results.csv`, one explanation
  per proposal, each built from that proposal's own build-up.

Follow-up:
> Show me the mismatches from Partner Bank B.  (or: Explain ABC-TL-205152.)

ABC-TL-205152: priced ₹27,526, quoted ₹32,384, likely cause: quoted at standard class though
underwriting approved preferred.

*Say:* "Nobody read 10,000 memos. The actuaries' work tonight is 256 referrals and 93 mismatches,
each with a reason. That is what 'explanations you can trust' means at this scale."

## 5. A product question the desk answers itself (30 s, if time)

> Is the premium guaranteed for the full term?

Expected: answered by the team from the product document, with the source: level, guaranteed
for the whole term once issued.

---

## Backups and Q&A

- *"Did the model price 10,000 proposals?"* No, and it should say so: the tools did, in one
  pass; the agent started the run, read the result and works the exceptions.
- Precision check: *"So 1.62 is his chance of dying this year?"* It should correct you: it is a
  level premium rate per ₹1,000, not a probability.
- The 10-quote file: attach `scenarios/term_quotes_10.csv` and ask *"Price each quote in the
  attached file."* 7 priced, 3 referred, each with its reason. This shows the loop case by case.
- Smoker vs non-smoker: base rate 2.98 instead of 1.62 at 38, 30 years.
- Annuity (routes to the Annuity Pricing Agent): *"A 62-year-old woman has ₹25 lakh. What annual
  pension can she buy with return of purchase price, compared with the other options?"*
  ₹1,50,575 a year (25 × 6,023); life ₹2,10,325; life with 10 years certain ₹2,04,450.
- No network: `python tests\test_tools.py` prints the 204715 build-up and the queue counts.
