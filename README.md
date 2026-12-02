# ABC Life Pricing Desk (CILA 2026 live demo)

The life version of the health pricing desk: same stack (Agno + Gemini + AgentOS, chat UI at
os.agno.com), same shape (two specialist agents and a route-mode team). ABC Life, its products,
its rate tables and every quote are hypothetical.

| Component | Health desk equivalent | What it does |
|---|---|---|
| **Term Pricing Agent** | IP Pricing Agent | base rate × underwriting class × high sum assured rebate, explained factor by factor and as a difference from the base-rate premium; runs the 31 March queue; refers anything outside the approved basis |
| **Annuity Pricing Agent** | PMI Pricing Agent | annual income per ₹1 lakh of purchase price, by age, sex and option |
| **ABC Life Pricing Desk** (Team) | ABC Health Pricing Desk | routes each question; answers product questions itself from the product documents, with sources |

**The rule that matters.** The model picks the tools and writes the English. Python reads the
approved tables and computes every number. A case outside the basis raises an error in Python,
so the agent can only refer it, never estimate it.

## Run it (Windows, from this folder)

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env          (then paste your Gemini key into .env)
python tests\test_tools.py      (should end with ALL CHECKS PASSED; no key needed)
python app.py                   (serves on http://localhost:7777)
```

Open https://os.agno.com, add an OS pointing at `http://localhost:7777`, and pick the
**ABC Life Pricing Desk** team (or an agent directly). Tool calls show in the chat as they happen.

The Suitability Desk also uses port 7777. Run one app at a time, or start this one on another
port: in `app.py`, change `port=7777` to `port=7778`.

Hosted option: `render.yaml` deploys it on Render (New → Blueprint). Use `plan: starter` on the
day so it does not sleep.

## The basis (all in `config.py` and `data/`)

- **Term premium** = (sum assured / 1,000) × base rate × class factor × high-SA rebate, rounded to the rupee.
- **Base rate**: `data/term_rates.csv`, level annual premium per ₹1,000 by age (18–65), sex, smoker
  (NS/S) and term (10–40 in fives), only where maturity age ≤ 85. Built once by
  `data/make_tables.py` from an illustrative mortality basis, scaled so male 38 NS 30-year = 1.62.
- **Class factor**: preferred 0.85, standard 1.00; anything else goes to underwriting.
- **High-SA rebate**: ₹25 lakh–<50 lakh 1.00; ₹50 lakh–<1 crore 0.96; ₹1–<2 crore 0.92; ₹2–10 crore 0.88.
- **Difference from base**: every quote also shows how far the premium is from the base-rate
  premium (sum assured / 1,000 × base rate) and what each factor saved or added, in rupees.
  204715: ₹5,297 (21.8%) below ₹24,300; preferred class saves ₹3,645, the rebate ₹1,652.
- **No GST**: individual life premiums have been exempt since 22 September 2025.
- **31 March queue**: 10,000 proposals from three bank partners, each with the premium the bank
  quoted. One Python pass (about a third of a second): 9,744 priced, 9,651 reconcile, 256
  referred, 93 quoted premiums wrong (69 rebate left off, 24 standard class quoted for a preferred
  life), ₹5,67,531 a year overcharged in total. The agent starts the run and works the exceptions;
  it does not make 10,000 model calls.
- **Annuity**: `data/annuity_rates.csv`, annual income per ₹1 lakh, ages 40–85, options life,
  life with return of purchase price, life with 10 years certain; purchase price ₹1 lakh–₹5 crore.

## Layout

```
app.py                  AgentOS entrypoint (2 agents + 1 team)
config.py               model, factors, limits, loads the rate tables
agents/term_agent.py    system prompt (incl. the precision rule) + tools + loop limit
agents/annuity_agent.py
team/pricing_desk.py    route-mode team + product-document search
tools/term_pricing.py   rate lookup, class factor, SA rebate, premium, difference from base, guardrails
tools/year_end.py       the 31 March queue: price 10,000, reconcile to quoted, explain, list exceptions
tools/annuity_pricing.py
tools/policy_docs.py    TF-IDF search over data/term_product.md and data/annuity_product.md
data/                   rate tables (CSV), the generator, product documents
scenarios/              term_quotes_10.csv (7 priced, 3 referred), term_proposals_31mar.csv (10,000)
runs/                   year_end_results.csv, written by run_year_end_queue (gitignored)
tests/test_tools.py     every demo figure and guardrail, no API key needed
DEMO_SCRIPT.md          the live run sheet with expected answers
```
